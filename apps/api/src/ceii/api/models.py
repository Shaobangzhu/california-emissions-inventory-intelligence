"""Closed query vocabularies and decimal-preserving wire types."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

type Pollutant = Literal["PM10", "PM2.5"]
type Method = Literal["published_factor", "engineering_equation"]
type Basis = Literal[
    "published cells", "printed totals", "published_factor", "engineering_equation"
]
type Grain = Literal["county", "region", "road", "cell"]
type Road = Literal["Freeway", "Major", "Collector", "Local"]
type Basin = Literal["MD", "SC", "SS"]
type District = Literal["MOJ", "SC"]
type Result = Literal[
    "VERIFIED",
    "DISCREPANCY",
    "CONSISTENT_WITH_ROUNDING",
    "LIMITATION",
    "UNRESOLVED",
    "ZERO_REFERENCE",
    "RESPONSE",
]


class Empty(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Series(Empty):
    pollutant: Pollutant | None = None
    path: Method | None = None


class Experiments(Series):
    scenario: str | None = Field(None, pattern=r"^S0[1-8]_[a-z0-9_]{1,24}$")


class Locations(Empty):
    basin: Basin | None = None
    district: District | None = None

    @model_validator(mode="after")
    def pair(self) -> "Locations":
        if self.district == "MOJ" and self.basin not in (None, "MD"):
            raise ValueError("Invalid region")
        return self


class Factors(Locations):
    road: Road | None = None


class Roads(Series):
    road: Road | None = None


class Regions(Series, Locations):
    pass


class Cells(Regions, Roads):
    scenario: str = Field("baseline", pattern=r"^(baseline|S0[1-8]_[a-z0-9_]{1,24})$")


class Comparisons(Regions, Roads):
    grain: Grain = "county"
    basis: Literal["published cells", "printed totals", "published_factor"] | None = (
        None
    )

    @model_validator(mode="after")
    def compatible(self) -> "Comparisons":
        if (
            (self.road and self.grain not in ("cell", "road"))
            or ((self.basin or self.district) and self.grain not in ("cell", "region"))
            or (self.basis == "printed totals" and self.grain in ("cell", "road"))
            or self.basis == self.path == "published_factor"
        ):
            raise ValueError("Incompatible comparison")
        return self


class Error(BaseModel):
    error: Literal[
        "invalid_request",
        "version_conflict",
        "inventory_disabled",
        "exports_disabled",
        "inventory_unavailable",
        "database_unavailable",
        "method_not_allowed",
        "not_found",
        "internal_error",
    ]


class Version(BaseModel):
    dataset: str
    run: str
    version: str
    mode: Literal["local_preview", "private_demo"] = "local_preview"
    publication_authorized: Literal[False] = False


class Disabled(BaseModel):
    mode: Literal["disabled"] = "disabled"
    publication_authorized: Literal[False] = False


class Metadata(Version):
    geoid: str = "06065"
    county: str = "Riverside"
    year: int = 2023
    category: str = "Uncontrolled primary entrained paved road dust"
    unit: str = "US short tons/year"
    activity_unit: str = "million VMT/year"
    edition: str = "September 2026"
    engine: str = "prd-1"
    contract: str = "riverside-1"
    policy: str = "decimal50-even-1"
    computation: Literal["VERIFIED"] = "VERIFIED"
    scientific_status: str = "Research estimates with unresolved findings"
    limitations: tuple[str, ...] = (
        "PM2.5 is nested within PM10",
        "One county and year only",
        "No observations, exposure or compliance inference",
    )


class Report[T](Metadata):
    rows: list[T]


class Dimensions(BaseModel):
    basin: Basin | None
    district: District | None
    road: Road | None


class Aggregate(Dimensions):
    grain: Grain
    basis: Basis
    path: Method | None
    scenario: str | None
    pollutant: Pollutant
    annual_vmt_million: Decimal
    pm10_lb_per_million_vmt: Decimal | None
    mass: Decimal
    county_mass: Decimal
    contribution_pct: Decimal | None
    activity_pct: Decimal
    ranking: int
    difference_points: Decimal | None


class Delta(BaseModel):
    unit: str
    signed: Decimal
    absolute: Decimal
    relative_pct: Decimal | None
    zero_reference: bool
    result: Result


class Comparison(Dimensions, Delta):
    grain: Grain
    value_basis: Literal["published cells", "published_factor", "engineering_equation"]
    path: Method | None
    scenario: Literal["baseline"] | None
    pollutant: Pollutant
    basis: Literal["published cells", "printed totals", "published_factor"]
    calculated: Decimal
    reference: Decimal


class Factor(Dimensions, Delta):
    grain: Literal["cell"] = "cell"
    path: Literal["engineering_equation"]
    scenario: Literal["baseline"]
    published: Decimal
    equation: Decimal


class ResponseDelta(Delta):
    grain: Literal["county"] = "county"
    path: Method
    scenario: str
    pollutant: Pollutant
    title: str
    parameter: str
    parameter_unit: str
    original: Decimal
    modified: Decimal
    interpretation: str
    baseline: Literal["baseline"]
    reference: Decimal
    mass: Decimal
    applicable: Literal[True]


class Finding(BaseModel):
    code: str
    scope: str
    category: str
    severity: Literal["info", "warning"]
    result: Result
    detail: str
    evidence: Decimal | None
    unit: str
    source: str
    follow_up: str | None


class Source(BaseModel):
    role: Literal["method", "pilot", "context"]
    artifact: str
    parent: str | None
    sha256: str
    version: str


class Sources(Report[Source]):
    agency: str
    title: str = "Entrained Paved Road Dust, Section 7.9"
    canonical: str
    locator: str
    rights: str = "Local research only. Redistribution unresolved."


class Methodology(Metadata):
    allocation: str = (
        "County annual VMT × road fraction × basin/district fraction (Tables 2–3)"
    )
    published_factor: str = "Table 5 adjusted PM10 factor"
    engineering_equation: str = "Page 5: 10^6 × k × silt^0.91 × weight^1.02 × (1 - wet days / (4 × annual days))"
    conversion: str = "Million VMT × lb per million VMT / 2000. PM2.5 uses Profile 471 PM2.5 fraction divided by PM10 fraction."
    references: str = (
        "Tables 10–11. Cell sums and printed totals have distinct precision."
    )
    sensitivity: str = "Single-input experiments against matching baseline. No predictive or uncertainty interpretation."
    regional_limit: str = "Opposite MD/MOJ and MD/SC residuals partly cancel. County agreement cannot establish regional agreement."
    external_example: str = "El Dorado LT/ED Table 13 p. 33 Major PM10 prints 31.01 versus 31.09635770 from Steps 4 and 5. Excluded from Riverside."
