"""Compare reference estimates after calculation. Never infer activity from mass."""

from dataclasses import dataclass
from decimal import Decimal as D

from .domain import (
    EQUATION,
    FACTOR,
    LB_PER_TON,
    MASS,
    PUBLISHED,
    ROADS,
    Estimate,
    bounded,
    percent,
    scientific,
)


@dataclass(frozen=True)
class Difference:
    value: D
    reference: D
    signed: D
    absolute: D
    relative_pct: D | None
    unit: str
    result: str


@scientific
def difference(value: D, reference: D, unit: str, bound: D = D(0)) -> Difference:
    delta = value - reference
    result = "DISCREPANCY"
    if not reference:
        result = "ZERO_REFERENCE"
    elif not delta:
        result = "VERIFIED"
    elif abs(delta) <= bound:
        result = "CONSISTENT_WITH_ROUNDING"
    return Difference(
        value, reference, delta, abs(delta), percent(delta, reference), unit, result
    )


@dataclass(frozen=True)
class Comparison:
    scope: str
    pollutant: str
    basis: str
    reference_basis: str
    difference: Difference


@dataclass(frozen=True)
class Reference:
    region: str
    road: str | None
    pm10: D
    pm25: D


@scientific
def reconcile(
    baselines: tuple[Estimate, Estimate], references: tuple[Reference, ...]
) -> tuple[Comparison, ...]:
    published, equation = baselines
    if (published.path, equation.path) != (PUBLISHED, EQUATION):
        raise ValueError("Expected both named baselines in path order")
    expected = {(c.region, c.road) for c in published.cells}
    observed = {(r.region, r.road) for r in references if r.road is not None}
    if (
        len(references) != 20
        or expected != observed
        or {r.region for r in references if r.road is None}
        != {g.name for g in published.regions}
    ):
        raise ValueError("Incomplete or duplicate reference keys")
    comparisons = []
    for a, b in zip(published.cells, equation.cells, strict=True):
        comparisons.append(
            Comparison(
                f"{a.region}/{a.road}",
                "PM10",
                EQUATION,
                "Table 5",
                difference(
                    b.factor.lb_per_million_vmt, a.factor.lb_per_million_vmt, FACTOR
                ),
            )
        )
    for pollutant, field in (("PM10", "pm10"), ("PM2.5", "pm25")):
        keys: list[tuple[str | None, str | None]] = [
            (c.region, c.road) for c in published.cells
        ]
        keys.extend((g.name, None) for g in published.regions)
        keys.extend((None, r.name) for r in published.roads)
        keys.append((None, None))
        for region, road in keys:
            scope = "/".join(x for x in (region, road) if x) or "county"
            source = sum(
                (
                    D(getattr(x, field))
                    for x in references
                    if x.road
                    and (not region or x.region == region)
                    and (not road or x.road == road)
                ),
                D(0),
            )
            printed = sum(
                (
                    D(getattr(x, field))
                    for x in references
                    if not x.road and (not region or x.region == region)
                ),
                D(0),
            )
            if not road:
                # Four printed cells and one independent printed total per region.
                comparisons.append(
                    Comparison(
                        scope,
                        pollutant,
                        "published cells",
                        "printed totals",
                        difference(
                            source, printed, MASS, D("0.025") if region else D("0.100")
                        ),
                    )
                )
            masses = []
            for base in baselines:
                value = sum(
                    (
                        D(getattr(c, field))
                        for c in base.cells
                        if (not region or c.region == region)
                        and (not road or c.road == road)
                    ),
                    D(0),
                )
                masses.append(value)
                comparisons.append(
                    Comparison(
                        scope,
                        pollutant,
                        base.path,
                        "published cells",
                        difference(value, source, MASS),
                    )
                )
                if not road:
                    comparisons.append(
                        Comparison(
                            scope,
                            pollutant,
                            base.path,
                            "printed totals",
                            difference(value, printed, MASS),
                        )
                    )
            comparisons.append(
                Comparison(
                    scope,
                    pollutant,
                    EQUATION,
                    PUBLISHED,
                    difference(masses[1], masses[0], MASS),
                )
            )
    return tuple(comparisons)


@dataclass(frozen=True)
class Interval:
    road: str
    low: D
    high: D
    printed_low: D
    printed_high: D
    comparison: Difference
    overlap: bool


@scientific
def table13(
    activity: tuple[D, ...], factors: tuple[D, ...], printed: tuple[D, ...]
) -> tuple[Interval, ...]:
    half = D("0.005")
    rows = []

    def interval(road: str, low: D, high: D, value: D, reference: D) -> Interval:
        return Interval(
            road,
            low,
            high,
            reference - half,
            reference + half,
            difference(value, reference, MASS),
            low <= reference + half and high >= reference - half,
        )

    for v in (*activity, *factors, *printed):
        bounded(v, 10**9, positive=True)
        if v < half:
            raise ValueError("Expected positive two-decimal operands")
    for road, x, y, z in zip(ROADS, activity, factors, printed[:-1], strict=True):
        rows.append(
            interval(
                road,
                (x - half) * (y - half) / LB_PER_TON,
                (x + half) * (y + half) / LB_PER_TON,
                x * y / LB_PER_TON,
                z,
            )
        )
    rows.append(
        interval(
            "Total",
            sum((x.low for x in rows), D(0)),
            sum((x.high for x in rows), D(0)),
            sum((x.comparison.value for x in rows), D(0)),
            printed[-1],
        )
    )
    return tuple(rows)
