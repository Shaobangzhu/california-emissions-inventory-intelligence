"""Bounded reports over one validated snapshot. No offline runner imports."""

from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from . import models as m
from .selection import Selection

ROOT = Path(__file__).parent
SQL = {
    i: (ROOT.parent / "estimation" / "sql" / f"q{i:02}.sql").read_text()
    for i in range(9, 13)
}
SQL[13] = (ROOT / "q13.sql").read_text()
SQL[14] = """
SELECT d.role,a.artifact,a.parent,a.sha256,a.version,a.registry->>'agency' AS agency,
       a.registry->>'canonical' AS canonical,a.registry->>'locator' AS locator
FROM dataset_source d JOIN source_artifact a USING(artifact)
WHERE dataset=:dataset ORDER BY role
"""
REGIONS = (ROOT.parent / "inventory" / "sql" / "q04.sql").read_text()
COUNTY = (ROOT.parent / "inventory" / "sql" / "q05.sql").read_text()
# Q09 has exactly one published-cell comparison per matching path and grain.
SQL[9] = f"""
WITH reference_rows AS ({SQL[9]}), regions AS ({REGIONS}), county AS ({COUNTY}),
displayed AS (
 SELECT dataset,pollutant,basin,district,cell_sum,printed,unit,delta,absolute,relative_pct FROM regions
 UNION ALL
 SELECT dataset,pollutant,NULL,NULL,cell_sum,printed,unit,delta,absolute,relative_pct FROM county
), paired AS (
 SELECT a.*,b.calculated AS reconstructed
 FROM reference_rows a JOIN reference_rows b
 USING(dataset,run,pollutant,basis)
 WHERE a.path='engineering_equation' AND b.path='published_factor'
 AND a.basis='published cells'
 AND (a.basin,a.district,a.road) IS NOT DISTINCT FROM (b.basin,b.district,b.road)
)
SELECT * FROM reference_rows
UNION ALL
SELECT dataset,run,path,pollutant,basin,district,road,calculated,reconstructed,
 'published_factor',scenario,unit,calculated-reconstructed,abs(calculated-reconstructed),
 100*(calculated-reconstructed)/nullif(reconstructed,0),reconstructed=0 FROM paired
UNION ALL
SELECT dataset,:run,NULL,pollutant,basin,district,NULL,cell_sum,printed,
 'printed totals',NULL,unit,delta,absolute,relative_pct,printed=0 FROM displayed
ORDER BY path,pollutant,basis,basin,district,road
"""


class Invalid(Exception):
    pass


type Row = dict[str, Any]


def classify(number: int, row: Row) -> m.Result:
    if row["zero_reference"]:
        return "ZERO_REFERENCE"
    if number == 11:
        return "RESPONSE"
    if not row["signed"]:
        return "VERIFIED"
    if number == 9 and row["path"] is None:
        bound = Decimal("0.025") if row["basin"] else Decimal("0.100")
        if row["absolute"] <= bound:
            return "CONSISTENT_WITH_ROUNDING"
    return "DISCREPANCY"


class Snapshot:
    def __init__(self, db: AsyncConnection, pin: Selection, *, demo: bool = False):
        self.db = db
        self.pin = pin
        self.meta = m.Metadata(
            dataset=pin.dataset,
            run=pin.run,
            version=pin.version,
            mode="private_demo" if demo else "local_preview",
        )

    async def query(self, number: int, filters: m.Empty, **params: str) -> list[Row]:
        rows = await self.db.execute(text(SQL[number]), {**self.pin.params, **params})
        criteria = filters.model_dump(exclude_none=True)
        output = []
        for record in rows.mappings():
            row = dict(record)
            if number == 9:
                row["value_basis"] = row["path"] or "published cells"
                row["grain"] = (
                    ("cell" if row["road"] else "region")
                    if row["basin"]
                    else ("road" if row["road"] else "county")
                )
            if any(row[k] != v for k, v in criteria.items()):
                continue
            if number in (9, 10, 11):
                row["result"] = classify(number, row)
            if number == 12:
                external = row["scope"] == "LT/ED"
                row["source"] = (
                    "Table 13 p. 33, El Dorado only"
                    if external
                    else "Section 7.9, Tables 2–11"
                )
                row["follow_up"] = {
                    "UNRESOLVED": "Seek clarification of Step 6 before reuse.",
                    "LIMITATION": "Review original inputs and proxy assumptions.",
                    "DISCREPANCY": "Investigate input precision and regional residuals.",
                }.get(row["result"])
            output.append(row)
        if not output:
            raise Invalid
        return output

    async def report[T: BaseModel](
        self, model: type[T], number: int, filters: m.Empty, **params: str
    ) -> m.Report[T]:
        rows = await self.query(number, filters, **params)
        return m.Report(
            **self.meta.model_dump(), rows=[model.model_validate(row) for row in rows]
        )

    async def aggregates(
        self, grain: m.Grain, filters: m.Series
    ) -> m.Report[m.Aggregate]:
        scenario = filters.scenario if isinstance(filters, m.Cells) else "baseline"
        return await self.report(
            m.Aggregate, 13, filters, grain=grain, scenario=scenario
        )
