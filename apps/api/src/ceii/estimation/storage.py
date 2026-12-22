"""Atomic, append-only local batches with read-after-commit verification."""

from dataclasses import asdict
from pathlib import Path

from sqlalchemy import Connection, Table, select, text

from ceii.inventory.sources import Row
from ceii.local_db import connection

from . import schema as s
from .service import Batch, Source, batch

SQL = {
    f"q{i:02}": (Path(__file__).with_name("sql") / f"q{i:02}.sql").read_text()
    for i in range(8, 13)
}


def tables(result: Batch) -> dict[Table, list[Row]]:
    run = result.header["run"]
    definitions = []
    cells = []
    for case, estimate in result.executions:
        keys = {"run": run, "dataset": result.header["dataset"], "path": estimate.path}
        definitions.append({**keys, **asdict(case)})
        for c in estimate.cells:
            basin, district = c.region.split("/")
            cells.append(
                dict(
                    **keys,
                    scenario=case.scenario,
                    basin=basin,
                    district=district,
                    road=c.road,
                    annual_vmt_million=c.annual_vmt_million,
                    pm10_lb_per_million_vmt=c.factor.lb_per_million_vmt,
                    pm10=c.pm10,
                    pm25=c.pm25,
                )
            )
    return {
        s.run: [result.header],
        s.execution: definitions,
        s.fact: cells,
        s.finding: [dict(row, run=run) for row in result.checks],
    }


def verify(db: Connection, result: Batch, run: str) -> Row:
    if run != result.header["run"]:
        raise ValueError(
            "Run does not match selected dataset, inputs and calculation versions"
        )
    counts = {}
    for table, expected in tables(result).items():
        keys = [col.name for col in table.primary_key]

        def order(row: Row, keys: list[str] = keys) -> tuple[str, ...]:
            return tuple(row[key] for key in keys)

        statement = (
            select(*(table.c[k] for k in expected[0]))
            .where(table.c.run == run)
            .limit(len(expected) + 1)
        )
        actual = [dict(r) for r in db.execute(statement).mappings()]
        if sorted(actual, key=order) != sorted(expected, key=order):
            raise ValueError(f"Missing or conflicting {table.name} records")
        counts[table.name] = len(actual)
    return {**result.header, "counts": counts, "verification": "matched"}


def analyze(
    db: Connection, result: Batch, run: str, report: str = "all"
) -> dict[str, list[Row]]:
    verify(db, result, run)
    names = list(SQL) if report == "all" else [report]
    if any(n not in SQL for n in names):
        raise ValueError("Unknown calculation report")
    return {
        n: [
            dict(r)
            for r in db.execute(
                text(SQL[n]), {"dataset": result.header["dataset"], "run": run}
            ).mappings()
        ]
        for n in names
    }


def persist(src: Source) -> Row:
    with connection(write=True) as db:
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:dataset,0))"),
            {"dataset": src.candidate.dataset},
        )
        # Avoid input changes between comparison and insertion under READ COMMITTED.
        db.execute(
            text(
                "LOCK TABLE source_artifact,dataset_version,dataset_source,county_activity,road_input,region_input,published_cell,validation_evidence IN SHARE MODE"
            )
        )
        result = batch(db, src)
        run = result.header["run"]
        replay = db.scalar(select(s.run.c.run).where(s.run.c.run == run))
        if not replay:
            for table, rows in tables(result).items():
                db.execute(table.insert(), rows)
        verify(db, result, run)
    with connection() as fresh:
        checked = verify(fresh, batch(fresh, src), run)
    return {**checked, "action": "identical replay" if replay else "inserted"}
