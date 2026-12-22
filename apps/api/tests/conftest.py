"""Artificial data only. Production pins remain independent of these fixtures."""

import hashlib
import json
from itertools import product

import pytest

from ceii.inventory.normalize import FIELDS, PAGES, ROADS, UNIT
from ceii.inventory.sources import CONTEXT, METHOD, PILOT, Row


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
