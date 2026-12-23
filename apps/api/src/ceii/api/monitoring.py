"""One immutable, independently selected historical station table."""

import re
from decimal import Decimal
from typing import Annotated, Literal, Self

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models import Disabled
from .routes import Failure

type Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
type Token = Annotated[str, Field(pattern=r"^\d{1,4}(\.\d{1,2})?$")]


class Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Reported(Frozen):
    state: Literal["reported"]
    days: int = Field(ge=1, le=365)
    mean: Token
    peak: Token

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if Decimal(self.mean) > Decimal(self.peak):
            raise ValueError("Invalid peak")
        return self


class Blank(Frozen):
    state: Literal["unreported"]


class Station(Frozen):
    aqs: str = Field(pattern=r"^06065\d{4}$")
    name: str = Field(min_length=1, max_length=60)
    area: str = Field(min_length=1, max_length=80)
    record: str = Field(pattern=r"^(\d{5}\.html|[a-z-]{1,32}\.pdf)$")
    lat: str = Field(pattern=r"^3[34]\.\d{1,8}$")
    lon: str = Field(pattern=r"^-11[4-7]\.\d{1,8}$")
    datum: Literal["WGS84", "NAD83"]
    pm10: Reported
    pm25: Reported | Blank


class Projection(Frozen):
    geoid: Literal["06065"]
    year: Literal[2023]
    unit: Literal["µg/m³"]
    registry: Digest
    county_sha256: Digest
    boundary: tuple[tuple[float, float], ...] = Field(min_length=4, max_length=512)
    sites: tuple[Station, ...] = Field(min_length=6, max_length=6)

    @model_validator(mode="after")
    def complete(self) -> Self:
        if (
            len({s.aqs for s in self.sites}) != 6
            or len({s.name for s in self.sites}) != 6
            or sum(isinstance(s.pm25, Reported) for s in self.sites) != 3
            or self.boundary[0] != self.boundary[-1]
            or any(not (-118 < x < -114 and 33 < y < 35) for x, y in self.boundary)
        ):
            raise ValueError("Invalid coverage or extent")
        return self


class AirVersion(Frozen):
    version: Digest
    mode: Literal["local_preview", "private_demo"] = "local_preview"
    publication_authorized: Literal[False] = False


class Stations(Projection, AirVersion):
    source: str = "South Coast AQMD · 2023 Air Quality, page 2, Riverside rows"
    method: str = "Annual arithmetic mean and maximum 24-hour average. Days of data vary by site and particle size."
    qualifications: str = (
        "Note g combines reference and equivalent methods and excludes qualifying high-wind events. "
        "Note i uses reference measurements with supplemental data for gaps in Metropolitan Riverside and excludes qualifying fireworks events."
    )
    rights: str = "Private research review only. Redistribution unresolved."
    geography: str = "EPA AirData 2023 monitor coordinates · US Census Bureau TIGER/Line 2023 county, generalized NAD83"


class MonitoringError(BaseModel):
    error: Literal[
        "invalid_request",
        "version_conflict",
        "monitoring_disabled",
        "monitoring_unavailable",
        "internal_error",
    ]


router = APIRouter(
    prefix="/api/v1/monitoring",
    responses={n: {"model": MonitoringError} for n in (409, 422, 500, 503)},
)


def access(
    request: Request,
    response: Response,
    monitoring_version: Annotated[Digest | None, Header()] = None,
) -> Stations | None:
    response.headers["Cache-Control"] = "no-store"
    selected: Stations | None = request.app.state.monitoring
    if selected is None and request.app.state.demo in ("monitoring", "both"):
        raise Failure(503, "monitoring_unavailable")
    h = request.headers
    origins = request.app.state.origins
    if selected and selected.mode == "private_demo":
        origins = [f"http://{h.get('host', '')}"]
    if (
        request.query_params
        or len(h.getlist("monitoring-version")) > 1
        or "inventory-version" in h
        or (
            selected
            and (
                len(h.getlist("host")) != 1
                or not re.fullmatch(
                    r"(?:localhost|127[.]0[.]0[.]1)(?::[0-9]{1,5})?", h["host"]
                )
                or any(o not in origins for o in h.getlist("origin"))
            )
        )
    ):
        raise Failure(422, "invalid_request")
    if selected and monitoring_version and monitoring_version != selected.version:
        raise Failure(409, "version_conflict")
    return selected


Air = Annotated[Stations | None, Depends(access)]


@router.get("/status")
async def monitoring_status(data: Air) -> AirVersion | Disabled:
    return AirVersion(version=data.version, mode=data.mode) if data else Disabled()


@router.get("/stations")
async def stations(request: Request, data: Air) -> Stations:
    if data is None:
        raise Failure(503, "monitoring_disabled")
    if not request.headers.get("monitoring-version"):
        raise Failure(422, "invalid_request")
    return data
