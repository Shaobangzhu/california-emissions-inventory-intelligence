"""Independent local scale check. Requires the pinned worksheet environment."""

import csv
import json
from decimal import Decimal as D

from worksheet import DATA, number, optional, require, verify


def daily(path):
    import pymupdf

    with pymupdf.open(path) as doc:
        page = doc[92].get_text(sort=True)
    require(
        "2023 Maintained Miles" in page
        and "Table 6" in page
        and "DVMT) [1,000]" in page,
        "Caltrans units",
    )
    lines = [line.split() for line in page.splitlines()]
    (total,) = [row for row in lines if row[:2] == ["RIVERSIDE", "TOTAL"]]
    (subset,) = [row for row in lines if row[:2] == ["RIVERSIDE", "COUNTY"]]
    require(len(total) == len(subset) == 8, "Caltrans columns")
    rural, urban, all_travel = [number(v.replace(",", "")) for v in total[-3:]]
    require(rural + urban == all_travel, "Caltrans margin")
    return all_travel


def mobile(path):
    with path.open() as f:
        metadata = [next(f).strip() for _ in range(11)]
        require(
            metadata[:9]
            == [
                "Source: EMFAC2021 (v1.0.2) Emissions Inventory",
                "Region Type: County",
                "Region: Riverside",
                "Calendar Year: 2023",
                "Season: Annual",
                "EMFAC202X Categories: All categories",
                "Model Year: Aggregate",
                "Speed: Aggregate",
                "Fuel: All fuels",
            ]
            and "miles/year for Total VMT" in metadata[9]
            and "tons/year for Emissions" in metadata[9]
            and not metadata[10],
            "EMFAC metadata",
        )
        reader = csv.DictReader(f)
        require(
            len(set(reader.fieldnames)) == len(reader.fieldnames) == 68, "EMFAC schema"
        )
        rows = list(reader)
    require(
        len(rows) == 129
        and all(len(row) == 68 and None not in row.values() for row in rows),
        "EMFAC width",
    )
    require(len({r["Vehicle Category"] for r in rows}) == 52, "EMFAC classes")
    return sum(number(r["Total VMT"]) for r in rows)


def main():
    verify()
    registry = {r["path"]: r for r in json.loads((DATA / "manifest.json").read_bytes())}
    for name in ["processed/context.json", "raw/method.pdf", "processed/pilot.csv"]:
        require((DATA / name).is_file() and name in registry, "Missing primary source")
    optional()
    ref = number(
        json.loads((DATA / "processed/context.json").read_bytes())["million_vmt_year"]
    )
    require(ref > 0, "CARB activity")

    def show(name, unit, value, factor):
        annual = value * factor
        print(
            name,
            registry[name]["agency"],
            registry[name]["version"],
            "Riverside 2023",
            value,
            unit,
            "factor",
            factor,
            "million VMT/year",
            annual,
            "delta",
            annual - ref,
            "relative %",
            100 * (annual - ref) / ref,
        )

    show("raw/method.pdf", "million VMT/year", ref, D(1))
    for name in (
        "raw/current23.pdf",
        "raw/prd.pdf",
        "raw/mobile.csv",
        "raw/county.zip",
    ):
        path = DATA / name
        if not path.exists():
            print(name, "unavailable")
        elif name.endswith("pdf"):
            show(name, "thousand DVMT", daily(path), D(365) / 1000)
        elif name.endswith("csv"):
            show(name, "miles/year", mobile(path), D("0.000001"))
    print(
        "Scale comparison only. Public road, public fleet and planning coverage differ."
    )


if __name__ == "__main__":
    main()
