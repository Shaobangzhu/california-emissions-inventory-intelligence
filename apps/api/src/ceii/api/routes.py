"""Local research reads. Each response uses one repeatable-read transaction."""

import asyncio
import re
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.exceptions import HTTPException

from . import models as m
from .analytics import Invalid, Snapshot
from .exports import Export, csv_body, records
from .selection import DEMO_FINGERPRINT, FINGERPRINT, Selection


class Failure(Exception):
    def __init__(self, status: int, error: str):
        self.status = status
        self.error = error


def install(app: FastAPI, selection: Selection | None) -> None:
    app.state.selection = selection
    app.include_router(router)

    @app.exception_handler(Exception)
    @app.exception_handler(Failure)
    @app.exception_handler(RequestValidationError)
    @app.exception_handler(Invalid)
    @app.exception_handler(HTTPException)
    async def error(request: Request, exc: Exception) -> JSONResponse:
        headers = {"Cache-Control": "no-store"}
        if isinstance(exc, Failure):
            status, code = exc.status, exc.error
        elif isinstance(exc, HTTPException):
            status = exc.status_code
            code = "method_not_allowed" if status == 405 else "not_found"
            if exc.headers:
                headers.update(exc.headers)
        elif isinstance(exc, (Invalid, RequestValidationError)):
            status, code = 422, "invalid_request"
        else:
            status, code = 500, "internal_error"
        return JSONResponse({"error": code}, status, headers)


async def access(
    request: Request,
    response: Response,
    inventory_version: Annotated[
        str | None, Header(pattern=r"^[a-f0-9]{64}\.[a-f0-9]{64}$")
    ] = None,
) -> AsyncIterator[Snapshot | None]:
    response.headers["Cache-Control"] = "no-store"
    if (
        len(request.query_params.multi_items()) != len(request.query_params)
        or len(request.headers.getlist("inventory-version")) > 1
    ):
        raise Invalid
    pin: Selection | None = request.app.state.selection
    demo = request.app.state.demo in ("inventory", "both")
    if pin is None:
        if demo:
            raise Failure(503, "inventory_unavailable")
        yield None
        return
    if not re.fullmatch(
        r"(?:localhost|127[.]0[.]0[.]1)(?::[0-9]{1,5})?",
        request.headers.get("host", ""),
    ):
        raise Invalid
    if inventory_version and inventory_version != pin.version:
        raise Failure(409, "version_conflict")
    engine: AsyncEngine = request.app.state.engine
    try:
        async with asyncio.timeout(5), engine.begin() as db:
            await db.execute(
                text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            )
            await db.execute(text("SET LOCAL statement_timeout=2000"))
            await db.execute(text("SET LOCAL search_path=public"))
            if (
                await db.scalar(DEMO_FINGERPRINT if demo else FINGERPRINT, pin.params)
                != pin.fingerprint
            ):
                raise Failure(503, "inventory_unavailable")
            yield Snapshot(db, pin, demo=demo)
    except (SQLAlchemyError, TimeoutError, OSError):
        raise Failure(503, "database_unavailable") from None


Maybe = Annotated[Snapshot | None, Depends(access, scope="function")]


async def require(snapshot: Maybe) -> Snapshot:
    if snapshot is None:
        raise Failure(503, "inventory_disabled")
    return snapshot


Selected = Annotated[Snapshot, Depends(require, scope="function")]
errors: dict[int | str, dict[str, Any]] = {
    n: {"model": m.Error} for n in (409, 422, 500, 503)
}
router = APIRouter(prefix="/api/v1", responses=errors)


@router.get("/inventory/status")
async def status(
    snapshot: Maybe, query: Annotated[m.Empty, Query()]
) -> m.Version | m.Disabled:
    if snapshot is None:
        return m.Disabled()
    return m.Version.model_validate(snapshot.meta.model_dump())


@router.get("/inventory/metadata")
async def metadata(
    snapshot: Selected, query: Annotated[m.Empty, Query()]
) -> m.Metadata:
    return snapshot.meta


@router.get("/inventory/summary")
async def summary(
    snapshot: Selected, query: Annotated[m.Series, Query()]
) -> m.Report[m.Aggregate]:
    return await snapshot.aggregates("county", query)


@router.get("/inventory/roads")
async def roads(
    snapshot: Selected, query: Annotated[m.Roads, Query()]
) -> m.Report[m.Aggregate]:
    return await snapshot.aggregates("road", query)


@router.get("/inventory/regions")
async def regions(
    snapshot: Selected, query: Annotated[m.Regions, Query()]
) -> m.Report[m.Aggregate]:
    return await snapshot.aggregates("region", query)


@router.get("/inventory/cells")
async def cells(
    snapshot: Selected, query: Annotated[m.Cells, Query()]
) -> m.Report[m.Aggregate]:
    return await snapshot.aggregates("cell", query)


@router.get("/inventory/comparisons")
async def comparisons(
    snapshot: Selected, query: Annotated[m.Comparisons, Query()]
) -> m.Report[m.Comparison]:
    return await snapshot.report(m.Comparison, 9, query)


@router.get("/inventory/factors")
async def factors(
    snapshot: Selected, query: Annotated[m.Factors, Query()]
) -> m.Report[m.Factor]:
    return await snapshot.report(m.Factor, 10, query)


@router.get("/inventory/sensitivity")
async def sensitivity(
    snapshot: Selected, query: Annotated[m.Experiments, Query()]
) -> m.Report[m.ResponseDelta]:
    return await snapshot.report(m.ResponseDelta, 11, query)


@router.get("/inventory/quality")
async def quality(
    snapshot: Selected, query: Annotated[m.Empty, Query()]
) -> m.Report[m.Finding]:
    return await snapshot.report(m.Finding, 12, query)


@router.get("/inventory/methodology")
async def methodology(
    snapshot: Selected, query: Annotated[m.Empty, Query()]
) -> m.Methodology:
    return m.Methodology.model_validate(snapshot.meta.model_dump())


@router.get("/inventory/sources")
async def sources(snapshot: Selected, query: Annotated[m.Empty, Query()]) -> m.Sources:
    rows = await snapshot.query(14, query)
    method = next(r for r in rows if r["role"] == "method")
    return m.Sources.model_validate(
        {
            **snapshot.meta.model_dump(),
            "agency": method["agency"],
            "locator": method["locator"],
            "canonical": method["canonical"],
            "rows": rows,
        }
    )


async def local_export(snapshot: Selected) -> Snapshot:
    if snapshot.meta.mode != "local_preview":
        raise Failure(403, "exports_disabled")
    return snapshot


LocalExport = Annotated[Snapshot, Depends(local_export, scope="function")]


@router.get("/exports/inventory.json", responses={403: {"model": m.Error}})
async def export_json(
    snapshot: LocalExport, query: Annotated[m.Roads, Query()], response: Response
) -> list[Export]:
    response.headers["Content-Disposition"] = 'attachment; filename="ceii-roads.json"'
    return await records(snapshot, query)


@router.get(
    "/exports/inventory.csv",
    response_class=Response,
    responses={
        403: {"model": m.Error},
        200: {"content": {"text/csv": {"schema": {"type": "string"}}}},
    },
)
async def export_csv(
    snapshot: LocalExport, query: Annotated[m.Roads, Query()]
) -> Response:
    return Response(
        csv_body(await records(snapshot, query)),
        media_type="text/csv",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="ceii-roads.csv"',
        },
    )
