"""Normalize the verified worksheet without calculating emissions."""

import csv
import io
import re
from dataclasses import dataclass
from decimal import Decimal as D
from decimal import localcontext
from itertools import product
from typing import Any

import pandas as pd  # type: ignore[import-untyped]

from .sources import CONTEXT, METHOD, PILOT, Finding, Row, decode, digest

FIELDS = [
    "year",
    "geoid",
    "county",
    "basin",
    "district",
    "road",
    "region_fraction",
    "road_fraction",
    "silt_g_m2",
    "pm10_lb_per_million_vmt",
    "published_pm10",
    "published_pm25",
    "unit",
    "pages",
]
ROADS = ("Freeway", "Major", "Collector", "Local")
PAGES = {
    "MD/MOJ": "7/10/13/14/23/25",
    "MD/SC": "7/10/13/15/24/26",
    "SC/SC": "7/10/13/15/24/26",
    "SS/SC": "7/11/13/15/24/26",
}
UNIT = "US short tons/year"
KEY = ["year", "geoid", "basin", "district", "road"]
SCALARS = ["million_vmt_year", "wet_days", "tons", "k", "days"]


def decimal(value: object, artifact: str, field: str, record: str) -> D:
    if not isinstance(value, str):
        raise Finding("type", artifact, field, record)
    code = {
        "": "missing",
        "suppressed": "suppressed",
        "s": "suppressed",
        "--": "suppressed",
        "n/a": "not_applicable",
        "na": "missing",
        "null": "missing",
    }.get(value.strip().lower())
    if code:
        raise Finding(code, artifact, field, record)
    if value.lower().lstrip("+-") in {"nan", "inf", "infinity", "snan"}:
        raise Finding("nonfinite", artifact, field, record)
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", value):
        raise Finding("invalid_decimal", artifact, field, record)
    result = D(value)
    if result < 0 or (field.endswith("_fraction") and result > 1):
        raise Finding("range", artifact, field, record)
    return result


def context(raw: bytes) -> tuple[Row, dict[str, Row]]:
    doc = decode(raw, CONTEXT)
    if not isinstance(doc, dict) or set(doc) != {
        *SCALARS,
        "profile471",
        "row_totals",
        "table13_steps",
    }:
        raise Finding("schema", CONTEXT, "keys")

    def vector(values: object, field: str, size: int) -> list[D]:
        if not isinstance(values, list) or len(values) != size:
            raise Finding("shape", CONTEXT, field)
        return [
            decimal(x, CONTEXT, field, f"{field}[{i}]") for i, x in enumerate(values)
        ]

    county = {k: decimal(doc[k], CONTEXT, k, k) for k in SCALARS}
    county["profile25"], county["profile10"] = vector(
        doc["profile471"], "profile471", 2
    )
    if not 0 <= county["profile25"] <= county["profile10"] <= 1:
        raise Finding("particle_order", CONTEXT, "profile471")
    for k in ("profile10", "million_vmt_year", "tons", "k"):
        if county[k] <= 0:
            raise Finding("positive", CONTEXT, k)
    if county["days"] != 365 or county["wet_days"] > county["days"]:
        raise Finding("period", CONTEXT, "days")
    totals = doc["row_totals"]
    if not isinstance(totals, dict) or set(totals) != set(PAGES):
        raise Finding("regions", CONTEXT, "row_totals")
    printed = {}
    for key in PAGES:
        coarse, fine = vector(totals[key], "row_totals." + key, 2)
        if fine > coarse:
            raise Finding("particle_order", CONTEXT, "row_totals", key)
        printed[key] = {"pm10": coarse, "pm25": fine}
    steps = doc["table13_steps"]
    if not isinstance(steps, list) or len(steps) != 8:
        raise Finding("shape", CONTEXT, "table13_steps")
    for i, size in enumerate([5, 5, 1, 5, 4, 5, 5, 5]):
        vector(steps[i], f"table13_steps[{i}]", size)
    return county, printed


def frame(raw: bytes) -> Any:
    try:
        rows = list(csv.reader(io.StringIO(raw.decode(), newline=""), strict=True))
    except (UnicodeError, csv.Error):
        raise Finding("invalid_csv", PILOT, "format") from None
    if not rows or rows[0] != FIELDS:
        raise Finding("header", PILOT, "columns", "1")
    if len(rows) != 17:
        raise Finding("count", PILOT, "rows")
    for i, row in enumerate(rows[1:], 2):
        if len(row) != len(FIELDS):
            raise Finding("width", PILOT, "columns", str(i))
        for k, v in zip(FIELDS, row, strict=True):
            if not v.strip():
                raise Finding("missing", PILOT, k, str(i))
    df = pd.DataFrame(rows[1:], columns=FIELDS, dtype="string")
    df["source_row"] = df.index + 2
    if df.duplicated(KEY).any():
        raise Finding(
            "duplicate_key",
            PILOT,
            "key",
            str(df.loc[df.duplicated(KEY), "source_row"].iloc[0]),
        )
    for k, v in {
        "year": "2023",
        "geoid": "06065",
        "county": "Riverside",
        "unit": UNIT,
    }.items():
        wrong = df[k] != v
        if wrong.any():
            raise Finding("scope", PILOT, k, str(df.loc[wrong, "source_row"].iloc[0]))
    df["year"] = df.year.astype("int64")
    df["region"] = df.basin + "/" + df.district
    if set(zip(df.region, df.road, strict=True)) != set(product(PAGES, ROADS)):
        raise Finding("coverage", PILOT, "region/road")
    for r in df.itertuples():
        if r.pages != PAGES[r.region]:
            raise Finding("page_order", PILOT, "pages", str(r.source_row))
    for k in FIELDS[6:12]:
        df[k] = [decimal(x, PILOT, k, str(i)) for i, x in enumerate(df[k], 2)]
    bad = df.published_pm25 > df.published_pm10
    if bad.any():
        raise Finding(
            "particle_order",
            PILOT,
            "published_pm25",
            str(df.loc[bad, "source_row"].iloc[0]),
        )
    return df.sort_values(KEY)


def dimension(df: Any, keys: list[str], attrs: list[str]) -> Any:
    group = df.groupby(keys, sort=True, dropna=False)[attrs]
    for field, counts in group.nunique(dropna=False).items():
        if (counts != 1).any():
            raise Finding("inconsistent", PILOT, field, str(counts.idxmax()))
    return group.first().reset_index()


def allocate(roads: Any, regions: Any, cells: Any, vmt: D) -> D:
    for table, field in [(roads, "road_fraction"), (regions, "region_fraction")]:
        if table[field].sum() != 1:
            raise Finding("share_sum", PILOT, field)
    grid = roads.merge(regions, how="cross")
    try:
        joined = grid.merge(
            cells,
            on=["basin", "district", "road"],
            how="outer",
            indicator=True,
            validate="one_to_one",
        )
    except pd.errors.MergeError:
        raise Finding("cardinality", PILOT, "region/road") from None
    if len(joined) != 16 or not (joined["_merge"] == "both").all():
        raise Finding("coverage", PILOT, "region/road")
    joined["miles"] = joined.road_fraction * joined.region_fraction * vmt
    for keys, field in [
        (["road"], "road_fraction"),
        (["basin", "district"], "region_fraction"),
    ]:
        groups = joined.groupby(keys)
        if not (groups.miles.sum() == groups[field].first() * vmt).all():
            raise Finding("margin", PILOT, field)
    total = D(joined.miles.sum())
    if total != vmt:
        raise Finding("conservation", PILOT, "million_vmt_year")
    return total


@dataclass
class Candidate:
    sources: dict[str, Row]
    version: Row
    county: Row
    roads: list[Row]
    regions: list[Row]
    cells: list[Row]
    allocated: D

    @property
    def dataset(self) -> str:
        return str(self.version["dataset"])

    def summary(self) -> Row:
        return {
            "dataset": self.dataset,
            "county": 1,
            "year": self.county["year"],
            "geoid": self.county["geoid"],
            "edition": self.version["edition"],
            "road_sum": sum(r["road_fraction"] for r in self.roads),
            "region_sum": sum(r["region_fraction"] for r in self.regions),
            "factors": len(self.cells),
            "validation": "transcription and conservation passed",
            "roads": len(self.roads),
            "regions": len(self.regions),
            "cells": len(self.cells),
            "pollutant_values": 2 * len(self.cells),
            "printed_totals": 2 * len(self.regions),
            "million_vmt_year": self.allocated,
            "unit": self.county["unit"],
        }


def normalize(
    records: dict[str, Row],
    snapshot: dict[str, bytes],
    transformation: str = "pandas-1",
) -> Candidate:
    county, printed = context(snapshot[CONTEXT])
    df = frame(snapshot[PILOT])
    county.update(
        df.iloc[0][["geoid", "county", "unit"]].to_dict(), year=int(df.year.iloc[0])
    )
    roads = dimension(
        df, ["road"], ["road_fraction", "silt_g_m2", "pm10_lb_per_million_vmt"]
    )
    regions = dimension(df, ["basin", "district"], ["region_fraction"])
    cells = df[
        [
            "basin",
            "district",
            "road",
            "pm10_lb_per_million_vmt",
            "published_pm10",
            "published_pm25",
            "source_row",
            "pages",
        ]
    ].rename(columns={"published_pm10": "pm10", "published_pm25": "pm25"})
    with localcontext() as ctx:
        ctx.prec = 80
        total = allocate(roads, regions, cells, county["million_vmt_year"])
        for (basin, district), group in cells.groupby(["basin", "district"]):
            key = f"{basin}/{district}"
            for field in ("pm10", "pm25"):
                if abs(group[field].sum() - printed[key][field]) > D("0.025"):
                    raise Finding("outside_display_bound", CONTEXT, field, key)
    regional = regions.to_dict("records")
    for r in regional:
        r.update(printed[r["basin"] + "/" + r["district"]])
    version: Row = {
        "edition": records[METHOD]["version"],
        "scope": "06065/2023/Section 7.9/uncontrolled primary paved road dust/PM10/PM2.5/US short tons per year",
        "contract": "pilot-1",
        "transformation": transformation,
    }
    version["dataset"] = digest(
        [
            version,
            [(k, records[k]["version"], records[k]["sha256"]) for k in sorted(records)],
        ]
    )
    return Candidate(
        records,
        version,
        county,
        roads.drop(columns="pm10_lb_per_million_vmt").to_dict("records"),
        regional,
        cells.to_dict("records"),
        total,
    )
