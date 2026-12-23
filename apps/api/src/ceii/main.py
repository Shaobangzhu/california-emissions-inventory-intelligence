import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, SecretStr
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from . import demo
from .api import monitoring
from .api.routes import install
from .api.selection import DEMO_IDENTITY, Selection
from .config import Settings, database_url, test_target

Probe = Callable[[], Awaitable[bool]]
DEADLINE = 4.0
log = logging.getLogger("uvicorn.error")


class Live(BaseModel):
    status: Literal["live"] = "live"


class Ready(BaseModel):
    status: Literal["ready"] = "ready"


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"


async def probe_db(engine: AsyncEngine | None) -> bool:
    if engine is None:
        return False
    async with engine.connect() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = 1500"))
        return bool(await conn.scalar(text("SELECT 1")) == 1)


def get_probe(request: Request) -> Probe:
    return lambda: probe_db(request.app.state.engine)


async def select_demo(app: FastAPI, cfg: Settings, engine: AsyncEngine) -> None:
    # Failed selections stay unavailable. Probes remain independent.
    app.state.selection = app.state.monitoring = None
    try:
        package = demo.manifest(demo.MOUNT, cfg.ceii_demo_sha256)
        async with asyncio.timeout(DEADLINE), engine.begin() as db:
            await db.execute(text("SET LOCAL statement_timeout=2000"))
            if not await db.scalar(text("SELECT " + DEMO_IDENTITY)):
                raise ValueError("Unexpected runtime identity")
        if cfg.ceii_demo in ("inventory", "both"):
            app.state.selection = package.selection
        if cfg.ceii_demo in ("monitoring", "both"):
            app.state.monitoring = demo.stations(demo.MOUNT, package)
    except (OSError, ValueError, SQLAlchemyError, TimeoutError):
        log.warning('{"event":"demo_selection_failed"}')


def create_app(
    settings: Settings | None = None,
    *,
    selection: Selection | None = None,
    air: monitoring.Stations | None = None,
) -> FastAPI:
    cfg = settings or Settings()

    if (selection or air) and (
        (air is not None and air.mode != "local_preview")
        or cfg.environment != "development"
        or not cfg.database_url
        or database_url(cfg.database_url.get_secret_value()) != test_target()
    ):
        raise ValueError("Preview requires the dedicated development target")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = None
        if cfg.database_url:
            engine = create_async_engine(
                database_url(cfg.database_url.get_secret_value()),
                pool_size=2,
                max_overflow=0,
                pool_timeout=1,
                connect_args={"connect_timeout": 2},
                hide_parameters=True,
            )
        app.state.engine = engine
        try:
            if cfg.ceii_demo != "off" and engine is not None:
                await select_demo(app, cfg, engine)
            yield
        finally:
            if engine is not None:
                await engine.dispose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    if cfg.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.cors_origins,
            allow_methods=["GET"],
            allow_headers=["Inventory-Version", "Monitoring-Version"],
            expose_headers=["Content-Disposition"],
        )

    @app.get("/health")
    async def health() -> Live:
        return Live()

    @app.get("/ready", responses={503: {"model": Unavailable}}, response_model=Ready)
    async def ready(
        probe: Annotated[Probe, Depends(get_probe)],
    ) -> Ready | JSONResponse:
        try:
            async with asyncio.timeout(DEADLINE):
                if await probe():
                    return Ready()
        except (OSError, SQLAlchemyError, TimeoutError):
            log.info('{"event":"probe_exception"}')
        log.warning('{"event":"readiness_failed","status":503}')
        return JSONResponse(status_code=503, content=Unavailable().model_dump())

    app.state.demo = cfg.ceii_demo
    install(app, selection)
    app.state.monitoring = air
    app.state.origins = cfg.cors_origins
    app.include_router(monitoring.router)
    return app


def test_app() -> FastAPI:
    return create_app(
        Settings(
            database_url=SecretStr(test_target().render_as_string(hide_password=False)),
            environment="development",
        )
    )
