"""One small, ordered export shared by JSON and CSV."""

import csv
import io
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from . import models as m
from .analytics import Snapshot


class Export(BaseModel):
    dataset: str
    run: str
    version: str
    mode: Literal["local_preview"]
    geoid: str
    year: int
    category: str
    edition: str
    source: str = "CARB Section 7.9 Tables 10–11"
    grain: Literal["road"] = "road"
    road: m.Road
    pollutant: m.Pollutant
    path: m.Method
    scenario: Literal["baseline"] = "baseline"
    unit: str
    calculated: Decimal
    basis: Literal["published cells"] = "published cells"
    reference: Decimal
    signed: Decimal
    absolute: Decimal
    relative_pct: Decimal | None
    zero_reference: bool
    result: m.Result
    computation: str
    scientific_status: str
    publication_authorized: Literal[False] = False


async def records(snapshot: Snapshot, filters: m.Roads) -> list[Export]:
    query = m.Comparisons(**filters.model_dump(), grain="road", basis="published cells")
    rows = await snapshot.query(9, query)
    return [
        Export.model_validate({**snapshot.meta.model_dump(), **row}) for row in rows
    ]


def safe(value: object) -> str:
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    if value is None:
        return ""
    return str(value).lower() if isinstance(value, bool) else str(value)


def csv_body(rows: list[Export]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(Export.model_fields)
    for row in rows:
        writer.writerow(map(safe, row.model_dump().values()))
    return output.getvalue()
