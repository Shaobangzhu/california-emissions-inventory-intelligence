"""Section 7.9, September 2026. All masses are US short tons per year."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, localcontext
from decimal import Decimal as D
from functools import wraps
from itertools import product

EDITION = "September 2026"
ENGINE = "prd-1"
CONTRACT = "riverside-1"
POLICY = "decimal50-even-1"
PRECISION = 50
TOLERANCE = D("1e-42")
MILLION = D(1000000)
LB_PER_TON = D(2000)
SILT_POWER = D("0.91")
WEIGHT_POWER = D("1.02")
RAIN_DIVISOR = D(4)
MASS = "US short tons/year"
FACTOR = "lb PM10/million VMT"
ACTIVITY = "million VMT/year"
PUBLISHED = "published_factor"
EQUATION = "engineering_equation"
PATHS = (PUBLISHED, EQUATION)
ROADS = ("Freeway", "Major", "Collector", "Local")
REGIONS = ("MD/MOJ", "MD/SC", "SC/SC", "SS/SC")


def scientific[**P, T](function: Callable[P, T]) -> Callable[P, T]:
    @wraps(function)
    def scoped(*args: P.args, **kwargs: P.kwargs) -> T:
        with localcontext(Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)):
            return function(*args, **kwargs)

    return scoped


def bounded(value: D, high: int, *, positive: bool = False) -> None:
    if (
        not isinstance(value, D)
        or not value.is_finite()
        or not 0 <= value <= high
        or (positive and not value)
        or len(value.as_tuple().digits) > PRECISION
        or not -100 <= int(value.as_tuple().exponent) <= 14
    ):
        raise ValueError(
            "Expected a finite Decimal within the supported engineering bounds"
        )


@scientific
def close(a: D, b: D) -> bool:
    return abs(a - b) <= TOLERANCE * max(D(1), abs(a), abs(b))


@scientific
def percent(part: D, total: D) -> D | None:
    return 100 * part / total if total else None


@dataclass(frozen=True)
class Road:
    name: str
    fraction: D
    silt_g_m2: D


@dataclass(frozen=True)
class Region:
    name: str
    fraction: D


@dataclass(frozen=True)
class PublishedFactor:
    region: str
    road: str
    lb_per_million_vmt: D


@dataclass(frozen=True)
class Inputs:
    annual_vmt_million: D
    weight_us_tons: D
    wet_days: D
    averaging_days: D
    k_lb_per_vmt: D
    profile10: D
    profile25: D
    roads: tuple[Road, ...]
    regions: tuple[Region, ...]
    factors: tuple[PublishedFactor, ...]
    mass_unit: str = MASS
    factor_unit: str = FACTOR
    activity_unit: str = ACTIVITY

    @property
    @scientific
    def ratio(self) -> D:
        bounded(self.profile10, 1, positive=True)
        bounded(self.profile25, 1)
        if self.profile25 > self.profile10:
            raise ValueError("Invalid Profile 471 particle order")
        return self.profile25 / self.profile10

    @scientific
    def validate(self) -> None:
        if (self.mass_unit, self.factor_unit, self.activity_unit) != (
            MASS,
            FACTOR,
            ACTIVITY,
        ):
            raise ValueError("Unsupported measurement units")
        bounded(self.annual_vmt_million, 10**9)
        bounded(self.ratio, 1)
        bounded(self.weight_us_tons, 1000, positive=True)
        bounded(self.k_lb_per_vmt, 1, positive=True)
        precipitation(self.wet_days, self.averaging_days)
        if (
            len(self.roads) != 4
            or len(self.regions) != 4
            or len(self.factors) != 16
            or (
                {r.name for r in self.roads} != set(ROADS)
                or {g.name for g in self.regions} != set(REGIONS)
                or {(f.region, f.road) for f in self.factors}
                != set(product(REGIONS, ROADS))
            )
        ):
            raise ValueError("Expected unique Riverside region and roadway coverage")
        for items in (self.regions, self.roads):
            for item in items:
                bounded(item.fraction, 1)
            with localcontext() as ctx:
                ctx.prec = 110
                if sum(item.fraction for item in items) != 1:
                    raise ValueError("Activity fractions must sum to one")
        for r in self.roads:
            bounded(r.silt_g_m2, 10000)
        for f in self.factors:
            bounded(f.lb_per_million_vmt, 10**9)


@scientific
def precipitation(wet_days: D, days: D) -> D:
    bounded(days, 365, positive=True)
    bounded(wet_days, 365)
    if days != 365 or wet_days > days:
        raise ValueError("Expected 0 to 365 wet days in 2023")
    return 1 - wet_days / (RAIN_DIVISOR * days)


@scientific
def silt_term(silt_g_m2: D) -> D:
    bounded(silt_g_m2, 10000)
    return silt_g_m2**SILT_POWER


@scientific
def weight_term(weight_us_tons: D) -> D:
    bounded(weight_us_tons, 1000, positive=True)
    return weight_us_tons**WEIGHT_POWER


@dataclass(frozen=True)
class Factor:
    lb_per_vmt: D
    lb_per_million_vmt: D
    unadjusted_lb_per_vmt: D | None = None
    precipitation_adjustment: D | None = None
    silt_contribution: D | None = None
    weight_contribution: D | None = None


@scientific
def equation(data: Inputs, road: Road) -> Factor:
    bounded(data.k_lb_per_vmt, 1, positive=True)
    silt = silt_term(road.silt_g_m2)
    weight = weight_term(data.weight_us_tons)
    dry = data.k_lb_per_vmt * silt * weight
    rain = precipitation(data.wet_days, data.averaging_days)
    adjusted = dry * rain
    return Factor(adjusted, adjusted * MILLION, dry, rain, silt, weight)


@scientific
def mass(annual_vmt_million: D, lb_per_million_vmt: D) -> D:
    bounded(annual_vmt_million, 10**9)
    bounded(lb_per_million_vmt, 10**14)
    return annual_vmt_million * lb_per_million_vmt / LB_PER_TON


@dataclass(frozen=True)
class Total:
    annual_vmt_million: D
    pm10: D
    pm25: D


@dataclass(frozen=True)
class Cell(Total):
    region: str
    road: str
    factor: Factor


@dataclass(frozen=True)
class Group(Total):
    name: str
    pm10_pct: D | None
    pm25_pct: D | None


@dataclass(frozen=True)
class Estimate:
    path: str
    ratio: D
    cells: tuple[Cell, ...]
    roads: tuple[Group, ...]
    regions: tuple[Group, ...]
    county: Total


@scientific
def total(rows: Iterable[Total]) -> Total:
    vmt = coarse = fine = D(0)
    for row in rows:
        vmt += row.annual_vmt_million
        coarse += row.pm10
        fine += row.pm25
    return Total(vmt, coarse, fine)


def margins(
    cells: tuple[Cell, ...], county: Total, data: Inputs, by_road: bool
) -> tuple[Group, ...]:
    groups = []
    items: tuple[Road | Region, ...] = data.roads if by_road else data.regions
    for item in sorted(items, key=lambda x: x.name):
        t = total(c for c in cells if (c.road if by_road else c.region) == item.name)
        if not close(t.annual_vmt_million, item.fraction * data.annual_vmt_million):
            raise ArithmeticError("Activity margin failed")
        groups.append(
            Group(
                t.annual_vmt_million,
                t.pm10,
                t.pm25,
                item.name,
                percent(t.pm10, county.pm10),
                percent(t.pm25, county.pm25),
            )
        )
    check = total(groups)
    for result, expected, shares in (
        (check.pm10, county.pm10, [g.pm10_pct for g in groups]),
        (check.pm25, county.pm25, [g.pm25_pct for g in groups]),
    ):
        if not close(result, expected) or (
            expected
            and not close(sum((s for s in shares if s is not None), D(0)), D(100))
        ):
            raise ArithmeticError("Mass or percentage margin failed")
    return tuple(groups)


@scientific
def calculate(data: Inputs, path: str, *, ratio: D | None = None) -> Estimate:
    if path not in PATHS:
        raise ValueError("Unknown calculation path")
    data.validate()
    ratio = data.ratio if ratio is None else ratio
    bounded(ratio, 1)
    roads = {r.name: r for r in data.roads}
    regions = {r.name: r for r in data.regions}
    factors = (
        {r.name: equation(data, r) for r in data.roads} if path == EQUATION else {}
    )
    rows = []
    for f in sorted(data.factors, key=lambda x: (x.region, x.road)):
        ef = f.lb_per_million_vmt
        factor = factors[f.road] if path == EQUATION else Factor(ef / MILLION, ef)
        activity = (
            data.annual_vmt_million
            * roads[f.road].fraction
            * regions[f.region].fraction
        )
        pm10 = mass(activity, factor.lb_per_million_vmt)
        pm25 = pm10 * ratio
        if not 0 <= pm25 <= pm10 or not close(
            pm10 * LB_PER_TON, activity * MILLION * factor.lb_per_vmt
        ):
            raise ArithmeticError("Particle nesting or factor conversion failed")
        rows.append(Cell(activity, pm10, pm25, f.region, f.road, factor))
    cells = tuple(rows)
    county = total(cells)
    if not close(county.annual_vmt_million, data.annual_vmt_million) or not close(
        county.pm25, county.pm10 * ratio
    ):
        raise ArithmeticError("County conservation failed")
    return Estimate(
        path,
        ratio,
        cells,
        margins(cells, county, data, True),
        margins(cells, county, data, False),
        county,
    )
