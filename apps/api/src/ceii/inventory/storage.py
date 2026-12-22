"""Compare complete candidate rows both before commit and on a new connection."""

from sqlalchemy import Connection, Table, select, text
from sqlalchemy.dialects.postgresql import insert

from ceii.local_db import connection

from . import schema as s
from .analytics import analyze, reconcile
from .normalize import Candidate
from .sources import CONTEXT, METHOD, PILOT, Row, digest


def artifacts(data: Candidate) -> list[Row]:
    return [
        {
            "artifact": digest(row),
            "path": path,
            "version": row["version"],
            "sha256": row["sha256"],
            "registry": row,
            "parent": None if path == METHOD else digest(data.sources[METHOD]),
        }
        for path in (METHOD, PILOT, CONTEXT)
        for row in [data.sources[path]]
    ]


def tables(data: Candidate) -> dict[Table, list[Row]]:
    evidence = [
        {
            "code": "transcription",
            "status": "pass",
            "detail": "Verified source contract, key coverage, nested masses and display bound",
        },
        {
            "code": "activity",
            "status": "pass",
            "detail": f"Both margins conserve {data.allocated} million vehicle-miles/year",
        },
    ]
    if data.sources[METHOD]["agency"] == "CARB":
        evidence.extend(
            [
                {
                    "code": "printed inputs",
                    "status": "limitation",
                    "detail": "Upstream activity precision unavailable",
                },
                {
                    "code": "Table 13 Major",
                    "status": "unresolved",
                    "detail": "Separate El Dorado example, p. 33, disjoint rounding intervals",
                },
            ]
        )
    return {
        s.version: [data.version],
        s.lineage: [
            {"role": role, "artifact": digest(data.sources[path])}
            for role, path in [
                ("method", METHOD),
                ("pilot", PILOT),
                ("context", CONTEXT),
            ]
        ],
        s.county: [data.county],
        s.road: data.roads,
        s.region: data.regions,
        s.cell: data.cells,
        s.evidence: evidence,
    }


def compare(db: Connection, data: Candidate) -> None:
    for table, expected in {s.artifact: artifacts(data), **tables(data)}.items():
        keys = [col.name for col in table.primary_key]
        columns = [table.c[k] for k in expected[0]]
        where = (
            table.c.artifact.in_([r["artifact"] for r in expected])
            if table is s.artifact
            else table.c.dataset == data.dataset
        )
        observed = [
            dict(x) for x in db.execute(select(*columns).where(where)).mappings()
        ]

        def order(x: Row, keys: list[str] = keys) -> tuple[str, ...]:
            return tuple(x[k] for k in keys if k != "dataset")

        if sorted(expected, key=order) != sorted(observed, key=order):
            raise ValueError(f"Conflicting or incomplete records in {table.name}")
    reconcile(data, analyze(db, data.dataset))


def verify(data: Candidate, dataset: str) -> Row:
    if dataset != data.dataset:
        raise ValueError("Dataset does not match verified inputs")
    with connection() as db:
        compare(db, data)
    return {**data.summary(), "verification": "matched", "reports_checked": 7}


def ingest(data: Candidate) -> Row:
    with connection(write=True) as db:
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:dataset,0))"),
            {"dataset": data.dataset},
        )
        replay = bool(
            db.scalar(
                select(s.version.c.dataset).where(s.version.c.dataset == data.dataset)
            )
        )
        if not replay:
            for row in artifacts(data):
                db.execute(
                    insert(s.artifact)
                    .values(row)
                    .on_conflict_do_nothing(index_elements=["artifact"])
                )
            for table, rows in tables(data).items():
                db.execute(
                    table.insert(), [dict(r, dataset=data.dataset) for r in rows]
                )
        compare(db, data)
    return {
        **verify(data, data.dataset),
        "action": "identical replay" if replay else "inserted",
    }
