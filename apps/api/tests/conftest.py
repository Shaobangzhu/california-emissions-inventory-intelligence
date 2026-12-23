"""Artificial data only. Production pins remain independent of these fixtures."""

import hashlib
import json
from collections.abc import Iterator
from itertools import product
from uuid import uuid4

import pytest
from sqlalchemy import select

from ceii.estimation import schema as s
from ceii.estimation.domain import EDITION
from ceii.estimation.service import Source
from ceii.inventory import schema as original
from ceii.inventory import storage as inventory
from ceii.inventory.normalize import FIELDS, PAGES, ROADS, UNIT, normalize
from ceii.inventory.sources import CONTEXT, METHOD, PILOT, Row
from ceii.local_db import connection


@pytest.fixture
def synthetic() -> tuple[dict[str, Row], dict[str, bytes]]:
    return artificial_source()


def artificial_source() -> tuple[dict[str, Row], dict[str, bytes]]:
    rows = [",".join(FIELDS)]
    for region, road in product(PAGES, ROADS):
        i = ROADS.index(road)
        rows.append(
            ",".join(
                [
                    "2023",
                    "06065",
                    "Riverside",
                    *region.split("/"),
                    road,
                    "0.25",
                    ["0.1", "0.2", "0.3", "0.4"][i],
                    "0.0123400",
                    str(i + 2),
                    str(i + 1),
                    "0",
                    UNIT,
                    PAGES[region],
                ]
            )
        )
    context = {
        "million_vmt_year": "123",
        "days": "365",
        "wet_days": "5",
        "k": "0.02",
        "tons": "3",
        "profile471": ["0.12", "0.6"],
        "row_totals": {k: ["9.99", "0"] for k in PAGES},
        "table13_steps": [["1"] * n for n in [5, 5, 1, 5, 4, 5, 5, 5]],
    }
    raw = {
        METHOD: b"%PDF-synthetic",
        PILOT: "\n".join(rows).encode(),
        CONTEXT: json.dumps(context).encode(),
    }
    records = {}
    for k, v in raw.items():
        records[k] = {
            "path": k,
            "agency": "Synthetic",
            "version": "synthetic",
            "sha256": hashlib.sha256(v).hexdigest(),
            "bytes": len(v),
            "retrieved": "2026-01-01T00:00:00Z",
            "canonical": "https://example.org/test",
            "final": "https://example.org/test",
            **{
                field: "synthetic"
                for field in [
                    "year",
                    "geography",
                    "units",
                    "selection",
                    "rights",
                    "schema",
                    "locator",
                    "history",
                    "access",
                    "status",
                ]
            },
        }
    return records, raw


@pytest.fixture
def sources(
    synthetic: tuple[dict[str, Row], dict[str, bytes]],
) -> Iterator[list[Source]]:
    records, raw = synthetic
    label = "synthetic-" + uuid4().hex
    raw[METHOD] += label.encode()
    # An artificial zero Freeway factor and zero fine fraction exercise SQL NULLs.
    raw[PILOT] = raw[PILOT].replace(b"0.0123400,2,", b"0.0123400,0,") + b"\n"
    raw[CONTEXT] = raw[CONTEXT].replace(b'"5"', b'"15"').replace(b'"0.12"', b'"0"')
    # Distinguish synthetic artifacts even in concurrent CI processes.
    for name, item in records.items():
        item.update(
            version=EDITION,
            sha256=hashlib.sha256(raw[name]).hexdigest(),
            bytes=len(raw[name]),
        )
    examples = [
        Source(normalize(records, raw, label + suffix), ()) for suffix in ("a", "b")
    ]
    ids = [x.candidate.dataset for x in examples]
    try:
        for x in examples:
            inventory.ingest(x.candidate)
        yield examples
    finally:
        with connection(write=True) as db:
            runs = select(s.run.c.run).where(s.run.c.dataset.in_(ids))
            for t in (s.finding, s.fact, s.execution):
                db.execute(t.delete().where(t.c.run.in_(runs)))
            db.execute(s.run.delete().where(s.run.c.dataset.in_(ids)))
            for table in reversed(list(inventory.tables(examples[0].candidate))):
                db.execute(table.delete().where(table.c.dataset.in_(ids)))
            db.execute(
                original.artifact.delete().where(
                    original.artifact.c.artifact.in_(
                        [
                            a["artifact"]
                            for a in inventory.artifacts(examples[0].candidate)
                        ]
                    ),
                    original.artifact.c.registry["agency"].astext == "Synthetic",
                    ~original.artifact.c.artifact.in_(
                        select(original.lineage.c.artifact)
                    ),
                )
            )
