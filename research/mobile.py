"""Local EMFAC process analysis. Only the registered snapshot can be stored."""

import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from decimal import Decimal as D
from decimal import InvalidOperation, localcontext

from worksheet import DATA, require

VERSION = "EMFAC2021 v1.0.2"
MANIFEST = "1c22fed4ba9f1b74f919e86e2a8b46c55bf8c84757501bbfc66c2e6741daf224"
HEADER = "ab48f36359ba945fd10cbdc048ff0b89ff9a61f1b79f946c4b35fef6c588011a"
METADATA = [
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
SIZES = ("PM10", "PM2.5")
PROCESSES = ("RUNEX", "IDLEX", "STREX", "TOTEX", "PMTW", "PMBW", "TOTAL")
FUELS = {
    "Diesel": 48,
    "Electricity": 35,
    "Natural Gas": 29,
    "Gasoline": 13,
    "Plug-in Hybrid": 4,
}
TOL = D("1e-10")


def read_registered():
    (entry,) = [
        r
        for r in json.loads((DATA / "manifest.json").read_bytes())
        if r["path"] == "raw/mobile.csv"
    ]
    require(
        hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
        == MANIFEST
        and entry["version"] == VERSION,
        "Mobile registry",
    )
    path = DATA / entry["path"]
    require(not path.is_symlink(), "Mobile source path")
    raw = path.read_bytes()
    require(
        len(raw) == entry["bytes"]
        and hashlib.sha256(raw).hexdigest() == entry["sha256"],
        "Mobile checksum",
    )
    require(hashlib.sha256(raw.splitlines()[11]).hexdigest() == HEADER, "Mobile header")
    return raw, entry["sha256"]


def parse(raw):
    stream = io.StringIO(raw.decode("utf-8"), newline="")
    require([stream.readline().strip() for _ in range(9)] == METADATA, "Metadata")
    units = stream.readline().strip()
    require(
        "miles/year for Total VMT," in units
        and ", tons/year for Emissions," in units
        and not stream.readline().strip(),
        "Units",
    )
    reader = csv.DictReader(stream)
    columns = reader.fieldnames or []
    required = {
        "Region",
        "Calendar Year",
        "Vehicle Category",
        "Model Year",
        "Speed",
        "Fuel",
        "Total VMT",
        *(f"{size}_{key}" for size in SIZES for key in PROCESSES),
    }
    require(
        len(columns) == len(set(columns)) == 68 and required <= set(columns), "Schema"
    )
    rows = list(reader)
    require(
        rows and all(None not in r and None not in r.values() for r in rows),
        "Row width",
    )
    return rows


def number(value):
    try:
        result = D(value)
    except InvalidOperation:
        raise ValueError("Missing or invalid number") from None
    require(result.is_finite() and result >= 0, "Finite nonnegative input")
    return result


def analyze(rows):
    seen = set()
    groups = defaultdict(Counter)
    with localcontext() as ctx:
        ctx.prec = 80
        for row in rows:
            category, fuel = row["Vehicle Category"], row["Fuel"]
            require(
                category.strip() and fuel in FUELS and (category, fuel) not in seen,
                "Vehicle key",
            )
            seen.add((category, fuel))
            require(
                row["Region"] == "Riverside"
                and row["Calendar Year"] == "2023"
                and row["Model Year"] == row["Speed"] == "Aggregate",
                "Row scope",
            )
            number(row["Total VMT"])
            for size in SIZES:
                values = {k: number(row[size + "_" + k]) for k in PROCESSES}
                if size == "PM10":
                    coarse = values
                else:
                    require(
                        all(values[k] <= coarse[k] for k in PROCESSES), "Nested sizes"
                    )
                require(
                    abs(sum(values[k] for k in PROCESSES[:3]) - values["TOTEX"]) < TOL,
                    "Exhaust decomposition",
                )
                values["wear"] = values["PMTW"] + values["PMBW"]
                require(
                    abs(values["TOTEX"] + values["wear"] - values["TOTAL"]) < TOL,
                    "Total decomposition",
                )
                if fuel == "Electricity":
                    require(
                        all(values[k] == 0 for k in PROCESSES[:4]), "Electric exhaust"
                    )
                for grain, name in (
                    ("county", "Riverside"),
                    ("fuel", fuel),
                    ("category", category),
                ):
                    groups[size, grain, name].update(values)
        require(seen, "No fleet")
        result = []
        for (size, grain, name), values in sorted(groups.items()):
            total = groups[size, "county", "Riverside"]["TOTAL"]
            result.append(
                {
                    "pollutant": size,
                    "grain": grain,
                    "name": name,
                    "mass": dict(values),
                    "county_total": total,
                    "county_pct": {
                        k: 100 * v / total if total else None for k, v in values.items()
                    },
                }
            )
        return result


def candidate():
    raw, digest = read_registered()
    rows = parse(raw)
    require(
        len(rows) == 129
        and len({r["Vehicle Category"] for r in rows}) == 52
        and Counter(r["Fuel"] for r in rows) == FUELS,
        "Coverage",
    )
    return {
        "schema": "mobile-1",
        "sha256": digest,
        "source": VERSION,
        "geoid": "06065",
        "year": 2023,
        "season": "Annual",
        "unit": "tons/year",
        "publication_authorized": False,
        "rows": analyze(rows),
    }


def store(report):
    dest = DATA / "processed" / (report["schema"] + "-" + report["sha256"] + ".json")
    payload = (
        json.dumps(report, default=str, ensure_ascii=False, sort_keys=True, indent=2)
        + "\n"
    ).encode()
    dest.parent.mkdir(exist_ok=True)
    try:
        with dest.open("xb") as f:
            f.write(payload)
    except FileExistsError:
        require(
            not dest.is_symlink() and dest.read_bytes() == payload,
            "Conflicting local mobile result",
        )
    return dest


if __name__ == "__main__":
    report = candidate()
    print(store(report).name)
    for row in report["rows"]:
        if row["grain"] == "county":
            print(row["pollutant"], report["unit"], row["mass"])
