"""Bind one verified snapshot to the calculation contract and scientific evidence."""

import json
from dataclasses import asdict, dataclass, replace
from decimal import Decimal as D
from hashlib import sha256

from sqlalchemy import Connection, select

from ceii.inventory import schema as source
from ceii.inventory.analytics import query
from ceii.inventory.normalize import Candidate, normalize
from ceii.inventory.sources import CONTEXT, Row, decode, inspect
from ceii.inventory.storage import compare

from .domain import (
    ACTIVITY,
    CONTRACT,
    EDITION,
    ENGINE,
    FACTOR,
    MASS,
    PATHS,
    POLICY,
    Estimate,
    Inputs,
    PublishedFactor,
    Region,
    Road,
    calculate,
    scientific,
)
from .reconciliation import (
    Comparison,
    Interval,
    Reference,
    difference,
    reconcile,
    table13,
)
from .sensitivity import BASELINE, Scenario, definitions, execute


@dataclass(frozen=True)
class Source:
    candidate: Candidate
    external: tuple[Interval, ...]


def archive(dataset: str) -> Source:
    records, snapshot, _ = inspect()
    candidate = normalize(records, snapshot)
    if dataset != candidate.dataset:
        raise ValueError(
            "Dataset does not match verified inputs. Run inventory validate."
        )
    steps = decode(snapshot[CONTEXT], CONTEXT)["table13_steps"]
    intervals = table13(
        tuple(map(D, steps[3][:4])), tuple(map(D, steps[4])), tuple(map(D, steps[5]))
    )
    if [x.road for x in intervals if not x.overlap] != ["Major", "Total"]:
        raise ValueError("Review unexpected Table 13 interval results")
    return Source(candidate, intervals)


@scientific
def inputs(db: Connection, data: Candidate) -> Inputs:
    if data.version["edition"] != EDITION or any(
        r["version"] != EDITION for r in data.sources.values()
    ):
        raise ValueError("Expected September 2026 sources")
    compare(db, data)
    # Use the same snapshot for the source comparison and numerical projection.
    county = (
        db.execute(select(source.county).where(source.county.c.dataset == data.dataset))
        .mappings()
        .one()
    )
    if (county["geoid"], county["year"], county["unit"]) != ("06065", 2023, MASS):
        raise ValueError("Unsupported county, inventory year or unit")
    rows = query(db, data.dataset, "q03")
    roads_in_db = db.execute(
        select(source.road)
        .where(source.road.c.dataset == data.dataset)
        .order_by(source.road.c.road)
    ).mappings()
    regions_in_db = db.execute(
        select(source.region)
        .where(source.region.c.dataset == data.dataset)
        .order_by(source.region.c.basin, source.region.c.district)
    ).mappings()
    cells = source.cell.c
    factors = tuple(
        PublishedFactor(f"{b}/{d}", r, v)
        for b, d, r, v in db.execute(
            select(
                cells.basin, cells.district, cells.road, cells.pm10_lb_per_million_vmt
            )
            .where(cells.dataset == data.dataset)
            .order_by(cells.basin, cells.district, cells.road)
        )
    )
    result = Inputs(
        county["million_vmt_year"],
        county["tons"],
        county["wet_days"],
        county["days"],
        county["k"],
        county["profile10"],
        county["profile25"],
        tuple(Road(r["road"], r["road_fraction"], r["silt_g_m2"]) for r in roads_in_db),
        tuple(
            Region(f"{r['basin']}/{r['district']}", r["region_fraction"])
            for r in regions_in_db
        ),
        factors,
    )
    result.validate()
    roads = {r.name: r.fraction for r in result.roads}
    regions = {g.name: g.fraction for g in result.regions}
    for row in rows:
        if (
            result.annual_vmt_million
            * roads[row["road"]]
            * regions[f"{row['basin']}/{row['district']}"]
            != row["allocated"]
        ):
            raise ArithmeticError("Activity differs from Q03")
    return result


def references(data: Candidate) -> tuple[Reference, ...]:
    return tuple(
        Reference(f"{r['basin']}/{r['district']}", r.get("road"), r["pm10"], r["pm25"])
        for r in data.cells + data.regions
    )


def identity(data: Inputs, dataset: str, engine: str = ENGINE) -> Row:
    versions = {
        "dataset": dataset,
        "engine": engine,
        "edition": EDITION,
        "policy": POLICY,
        "contract": CONTRACT,
    }
    canonical = replace(
        data,
        roads=tuple(sorted(data.roads, key=lambda x: x.name)),
        regions=tuple(sorted(data.regions, key=lambda x: x.name)),
        factors=tuple(sorted(data.factors, key=lambda x: (x.region, x.road))),
    )
    payload = [
        versions,
        asdict(canonical),
        PATHS,
        [asdict(s) for s in definitions(data)],
    ]
    run = sha256(
        json.dumps(payload, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()
    return dict(versions, run=run)


@scientific
def response(base: Estimate, case: Scenario, result: Estimate) -> Row:
    def change(value: D, reference: D, unit: str) -> Row:
        metrics = asdict(difference(value, reference, unit))
        metrics["result"] = "RESPONSE" if reference else "ZERO_REFERENCE"
        return metrics

    row: Row = {
        "path": result.path,
        "definition": asdict(case),
        "parameter_change": change(case.modified, case.original, case.parameter_unit),
        "pm10": change(result.county.pm10, base.county.pm10, MASS),
        "pm25": change(result.county.pm25, base.county.pm25, MASS),
        "regions": result.regions,
        "roads": result.roads,
    }
    if case.scenario == "S08_proxy":

        def local(estimate: Estimate) -> tuple[D, D, D]:
            factor = next(c.factor for c in estimate.cells if c.road == "Local")
            group = next(g for g in estimate.roads if g.name == "Local")
            return factor.lb_per_million_vmt, group.pm10, group.pm25

        row["local"] = {
            name: change(x, y, unit)
            for name, x, y, unit in zip(
                ("factor", "pm10", "pm25"),
                local(result),
                local(base),
                (FACTOR, MASS, MASS),
                strict=True,
            )
        }
    return row


def findings(source_data: Source, comparisons: tuple[Comparison, ...]) -> list[Row]:
    rows = []

    def record(
        code: str,
        scope: str,
        category: str,
        result: str,
        detail: str,
        value: D | None,
        unit: str,
    ) -> None:
        severity = (
            "info" if result in ("VERIFIED", "CONSISTENT_WITH_ROUNDING") else "warning"
        )
        rows.append(
            {
                "code": code,
                "scope": scope,
                "category": category,
                "severity": severity,
                "result": result,
                "detail": detail,
                "evidence": value,
                "unit": unit,
            }
        )

    record(
        "activity",
        "county",
        "computation",
        "VERIFIED",
        "Q03 and both margins conserve annual activity",
        source_data.candidate.allocated,
        ACTIVITY,
    )
    record(
        "units",
        "all paths",
        "unit conversion",
        "VERIFIED",
        "Per-mile and per-million mass agree, nested sizes",
        None,
        MASS,
    )
    record(
        "source",
        "source dataset",
        "transcription",
        "VERIFIED",
        "Compared all registered input rows and Q01 through Q07",
        None,
        "none",
    )
    record(
        "precision",
        "county",
        "input precision",
        "LIMITATION",
        "Rounded shares, original allocation unknown",
        None,
        "fraction",
    )
    record(
        "assumptions",
        "county",
        "methodology",
        "LIMITATION",
        "Fleet and silt proxies, no independent observations",
        None,
        "none",
    )
    for row in comparisons:
        if row.scope == "county" or row.basis == "published cells":
            diff = row.difference
            code = f"{row.scope}/{row.pollutant}/{row.basis}/{row.reference_basis}"
            record(
                code,
                row.scope,
                "display precision"
                if row.basis == "published cells"
                else "reconciliation",
                diff.result,
                "Signed residual. No scientific accuracy threshold.",
                diff.signed,
                diff.unit,
            )
    for example in source_data.external:
        record(
            "T13 " + example.road,
            "LT/ED",
            "external example",
            "CONSISTENT_WITH_ROUNDING" if example.overlap else "UNRESOLVED",
            "Step 4 × Step 5 versus Step 6 PM10. Cause undetermined.",
            example.comparison.signed,
            MASS,
        )
    return rows


@dataclass(frozen=True)
class Batch:
    header: Row
    executions: tuple[tuple[Scenario, Estimate], ...]
    checks: list[Row]


@scientific
def batch(db: Connection, src: Source, engine: str = ENGINE) -> Batch:
    data = inputs(db, src.candidate)
    first, second = (calculate(data, p) for p in PATHS)
    results = [(BASELINE, first), (BASELINE, second)]
    for case in definitions(data):
        for path in case.paths:
            results.append((case, execute(data, path, case)))
    comparisons = reconcile((first, second), references(src.candidate))
    return Batch(
        dict(identity(data, src.candidate.dataset, engine), status="VERIFIED"),
        tuple(results),
        findings(src, comparisons),
    )
