"""Run parameterized reports and reconcile them with source-grain arithmetic."""

from decimal import Decimal as D
from pathlib import Path

from sqlalchemy import Connection, select, text

from . import schema as s
from .normalize import Candidate
from .sources import Row

SQL = {
    f"q0{i}": (Path(__file__).with_name("sql") / f"q0{i}.sql").read_text()
    for i in range(1, 8)
}


def query(db: Connection, dataset: str, report: str) -> list[Row]:
    return [
        dict(r) for r in db.execute(text(SQL[report]), {"dataset": dataset}).mappings()
    ]


def analyze(db: Connection, dataset: str, report: str = "all") -> dict[str, list[Row]]:
    if not db.scalar(select(s.county.c.dataset).where(s.county.c.dataset == dataset)):
        raise ValueError("Unknown dataset")
    names = list(SQL) if report == "all" else [report]
    if any(k not in SQL for k in names):
        raise ValueError("Unknown report")
    if set(names).intersection(("q03", "q04", "q05", "q06")) and query(
        db, dataset, "q02"
    ):
        raise ValueError("Incomplete inventory. Inspect q02 and q07")
    return {k: query(db, dataset, k) for k in names}


def require(ok: bool, report: str) -> None:
    if not ok:
        raise ValueError(f"Independent reconciliation failed for {report}")


def percentage(part: D, total: D, actual: D | None) -> bool:
    if not total:
        return actual is None
    return actual is not None and abs(actual - 100 * part / total) < D("1e-12")


def reconcile(data: Candidate, reports: dict[str, list[Row]]) -> None:
    roads = {x["road"]: x["road_fraction"] for x in data.roads}
    regions = {(x["basin"], x["district"]): x for x in data.regions}
    cells = {(x["basin"], x["district"], x["road"]): x for x in data.cells}
    provenance = reports["q01"]
    require(
        len(provenance) == 3
        and {r["path"] for r in provenance} == set(data.sources)
        and all(
            r["cell_values"] == 32
            and r["totals"] == 8
            and r["factors"] == 16
            and r["validation"] == "pass"
            and r["dataset"] == data.dataset
            and r["edition"] == data.version["edition"]
            and r["version"] == data.sources[r["path"]]["version"]
            and r["agency_name"] == data.sources[r["path"]]["agency"]
            and r["unit"] == data.county["unit"]
            and r["pollutants"] == ["PM10", "PM2.5"]
            and r["sha256"] == data.sources[r["path"]]["sha256"]
            and set(r["roads"]) == set(roads)
            and set(r["regions"]) == {"/".join(k) for k in regions}
            for r in provenance
        ),
        "q01",
    )
    require(not reports["q02"], "q02")
    vmt = data.county["million_vmt_year"]
    allocations = reports["q03"]
    require(
        len(allocations) == 16
        and {(x["basin"], x["district"], x["road"]) for x in allocations} == set(cells),
        "q03",
    )
    for x in allocations:
        road = roads[x["road"]]
        region = regions[x["basin"], x["district"]]["region_fraction"]
        require(
            x["allocated"] == vmt * road * region
            and x["road_vmt"] == vmt * road
            and x["region_vmt"] == vmt * region
            and x["county_vmt"] == vmt
            and x["road_sum"] == sum(roads.values()) == 1
            and x["region_sum"]
            == sum(r["region_fraction"] for r in regions.values())
            == 1,
            "q03",
        )
    for name, size in [("q04", 8), ("q05", 2), ("q06", 8)]:
        require(
            len(reports[name]) == size
            and all(
                row["unit"] == data.county["unit"]
                and row["year"] == data.county["year"]
                and row["geoid"] == data.county["geoid"]
                for row in reports[name]
            ),
            name,
        )
    expected_residuals = set()
    for pollutant, field in [("PM10", "pm10"), ("PM2.5", "pm25")]:
        masses = {
            k: sum((D(x[field]) for x in data.cells if x["road"] == k), D(0))
            for k in roads
        }
        total = sum(masses.values(), D(0))
        for key, r in regions.items():
            mass = sum((D(cells[*key, k][field]) for k in roads), D(0))
            (row,) = [
                x
                for x in reports["q04"]
                if (x["basin"], x["district"]) == key and x["pollutant"] == pollutant
            ]
            check_difference(row, mass, r[field], "q04")
            if mass != r[field]:
                expected_residuals.add(("/".join((*key, pollutant)), mass - r[field]))
        (row,) = [x for x in reports["q05"] if x["pollutant"] == pollutant]
        check_difference(
            row, total, sum((D(r[field]) for r in data.regions), D(0)), "q05"
        )
        for name, m in masses.items():
            (row,) = [
                x
                for x in reports["q06"]
                if x["road"] == name and x["pollutant"] == pollutant
            ]
            require(
                row["mass"] == m
                and row["ranking"] == 1 + sum(v > m for v in masses.values())
                and row["road_fraction"] == roads[name]
                and percentage(m, total, row["contribution_pct"])
                and percentage(
                    m - total * roads[name], total, row["difference_points"]
                ),
                "q06",
            )
    require(
        not any(x["category"] == "integrity" for x in reports["q07"])
        and {
            (x["location"], x["delta"])
            for x in reports["q07"]
            if x["category"] == "display precision"
        }
        == expected_residuals,
        "q07",
    )


def check_difference(row: Row, mass: D, printed: D, report: str) -> None:
    delta = mass - printed
    require(
        row["cell_sum"] == mass
        and row["printed"] == printed
        and row["delta"] == delta
        and row["absolute"] == abs(delta)
        and percentage(delta, printed, row["relative_pct"])
        and (row["status"] == "zero reference") == (printed == 0),
        report,
    )
