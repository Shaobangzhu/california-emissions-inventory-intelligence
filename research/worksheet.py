"""Bounded worksheet for the archived Section 7.9 edition. No network calls."""

import csv
import hashlib
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, InvalidOperation
from itertools import product
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
ROADS = ("Freeway", "Major", "Collector", "Local")
REGIONS = ("MD/MOJ", "MD/SC", "SC/SC", "SS/SC")
FIELDS = (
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
)
UNIT = "US short tons/year"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify():
    entries = json.loads((DATA / "manifest.json").read_text())
    names = set()
    count = 0
    for item in entries:
        name = item["path"]
        require(
            name not in names and re.fullmatch(r"(raw|processed)/[\w.-]+", name), name
        )
        names.add(name)
        for key in (
            "agency",
            "version",
            "year",
            "geography",
            "units",
            "schema",
            "selection",
            "rights",
            "history",
            "status",
            "locator",
            "access",
        ):
            require(isinstance(item[key], str) and item[key].strip(), key)
        require(
            all(item[k].startswith("https://") for k in ("canonical", "final")), name
        )
        require(datetime.fromisoformat(item["retrieved"]).tzinfo is not None, name)
        require(
            item["bytes"] > 0 and re.fullmatch("[0-9a-f]{64}", item["sha256"]), name
        )
        path = DATA / name
        if path.exists():
            require(
                path.stat().st_size == item["bytes"] and digest(path) == item["sha256"],
                name,
            )
            count += 1
    require(
        {
            "raw/method.pdf",
            "raw/county.zip",
            "raw/mobile.csv",
            "processed/pilot.csv",
            "processed/context.json",
        }
        <= names,
        "required records",
    )
    print("Manifest records", len(names), "local byte matches", count)


def extract():
    import pymupdf

    doc = pymupdf.open(DATA / "raw/method.pdf")

    def page(n):
        return doc[n - 1].get_text(sort=True)

    def lines(*pages):
        for n in pages:
            for line in page(n).splitlines():
                if "Riverside" in line:
                    yield n, line.split()

    def table(first, size):
        data = {}
        for n, (basin, county, district, *values) in lines(first, first + 1):
            key = f"{basin}/{district}"
            require(
                county == "Riverside" and key not in data and len(values) == size, first
            )
            data[key] = (n, values)
        require(set(data) == set(REGIONS), first)
        return data

    ((_, (_, vmt, *roads)),) = lines(7)
    ((_, (_, rain)),) = lines(18)
    region, ef, coarse, fine = table(10, 1), table(14, 4), table(23, 5), table(25, 5)
    # Scalar transcription verified against the rendered pages and text layer.
    silts = ["0.015", "0.08", "0.08", "0.84"]
    for n, values in [
        (13, silts),
        (16, ["2.8 Tons"]),
        (20, ["0.0686", "0.4572"]),
        (5, ["0.0022", "0.91", "1.02", "365"]),
    ]:
        require(all(v in page(n) for v in values), n)
    sample = [
        re.findall(r"\d+\.\d{2}\b", line)
        for line in page(33).split("Steps")[-1].splitlines()
        if re.match(r"^[1-8]\s", line)
    ]
    require(list(map(len, sample)) == [5, 5, 1, 5, 4, 5, 5, 5], "Table 13")
    context = dict(
        million_vmt_year=vmt,
        wet_days=rain,
        tons="2.8",
        k="0.0022",
        days="365",
        profile471=["0.0686", "0.4572"],
        row_totals={},
        table13_steps=sample,
    )
    rows = []
    for key in REGIONS:
        context["row_totals"][key] = [coarse[key][1][-1], fine[key][1][-1]]
        refs = (
            "7/"
            + str(region[key][0])
            + "/13/"
            + "/".join(str(t[key][0]) for t in (ef, coarse, fine))
        )
        for i, road in enumerate(ROADS):
            rows.append(
                [
                    "2023",
                    "06065",
                    "Riverside",
                    *key.split("/"),
                    road,
                    region[key][1][0],
                    roads[i],
                    silts[i],
                    ef[key][1][i],
                    coarse[key][1][i],
                    fine[key][1][i],
                    UNIT,
                    refs,
                ]
            )
    out = DATA / "processed"
    out.mkdir(exist_ok=True)
    with (out / "pilot.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    (out / "context.json").write_text(json.dumps(context, indent=2) + "\n")


def number(x):
    try:
        n = D(x)
    except (InvalidOperation, TypeError):
        raise ValueError("missing or suppressed measurement") from None
    require(n.is_finite() and n >= 0, "invalid measurement")
    return n


def compare(label, calc, ref):
    diff = calc - ref
    print(
        label,
        *(f"{v:.8f}" for v in (calc, ref, diff, abs(diff))),
        f"{100 * diff / ref:.6f}%" if ref else "undefined",
    )


def check(rows, c):
    require(len(rows) == 16, "cardinality")
    keys = set()
    shares = {}
    road_data = {}
    ratio = number(c["profile471"][0]) / number(c["profile471"][1])
    vmt = number(c["million_vmt_year"])
    wet = number(c["wet_days"])
    days = number(c["days"])
    require(0 <= wet <= days and vmt > 0 and 0 < ratio <= 1, "county inputs")
    published = [D(0), D(0)]
    allocated = total = formula = local = D(0)
    zeros = 0
    for row in rows:
        require(set(row) == set(FIELDS) and all(row.values()), "incomplete")
        require(
            [row[k] for k in FIELDS[:3]] == ["2023", "06065", "Riverside"]
            and row["unit"] == UNIT,
            "scope",
        )
        key = row["basin"] + "/" + row["district"]
        road = row["road"]
        keys.add((key, road))
        r, s, silt, ef, a, b = [number(row[k]) for k in FIELDS[6:12]]
        zeros += sum(x == 0 for x in (r, s, silt, ef, a, b))
        require(r <= 1 and s <= 1 and b <= a, "bounds")
        require(
            shares.setdefault(key, r) == r
            and road_data.setdefault(road, (s, silt, ef)) == (s, silt, ef),
            "inconsistent attributes",
        )
        miles = vmt * r * s
        allocated += miles
        mass = miles * ef / 2000
        total += mass
        if road == "Local":
            local += mass
        predicted = (
            number(c["k"])
            * silt ** D("0.91")
            * number(c["tons"]) ** D("1.02")
            * (1 - wet / (4 * days))
        )
        formula += miles * predicted * 1000000 / 2000
        published[0] += a
        published[1] += b
        if (key, road) == ("MD/MOJ", "Freeway"):
            compare("example10", mass, a)
            compare("example25", mass * ratio, b)
    require(
        keys == set(product(REGIONS, ROADS)) and set(c["row_totals"]) == set(REGIONS),
        "keys",
    )
    require(
        sum(shares.values()) == sum(x[0] for x in road_data.values()) == 1
        and allocated == vmt,
        "VMT conservation",
    )
    require(
        total == vmt * sum(s * ef for s, _, ef in road_data.values()) / 2000,
        "mass conservation",
    )
    print(
        len(keys),
        "unique, zero measurements",
        zeros,
        "local %",
        100 * local / total if total else "undefined",
    )
    for i, mult in enumerate([D(1), ratio]):
        refs = [number(c["row_totals"][k][i]) for k in REGIONS]
        ref = sum(refs)
        print(
            "region shares implied by printed mass",
            [float(x / ref) for x in refs] if ref else "undefined",
        )
        for name, value in [
            ("cells", published[i]),
            ("T5", total * mult),
            ("equation", formula * mult),
        ]:
            compare(name, value, ref)
            if name != "cells":
                compare(name + " vs cells", value, published[i])
    steps = c["table13_steps"]
    subtotal = D(0)
    h = D("0.005")
    for road, x, y, z in zip(ROADS, steps[3][:4], steps[4], steps[5][:4], strict=True):
        x, y, z = map(number, (x, y, z))
        value = x * y / 2000
        subtotal += value
        compare(road, value, z)
        low, high = (x - h) * (y - h) / 2000, (x + h) * (y + h) / 2000
        print("interval", low, high, "overlap", low <= z + h and high >= z - h)
    compare("T13", subtotal, number(steps[5][-1]))


def optional():
    if (DATA / "raw/county.zip").exists():
        import shapefile
        from shapely.geometry import shape
        from zipfile import ZipFile

        archive = DATA / "raw/county.zip"
        with ZipFile(archive) as z:
            require(
                b"GCS_North_American_1983" in z.read("tl_2023_us_county.prj"), "NAD83"
            )
        with shapefile.Reader(str(archive)) as r:
            (i,) = [
                i
                for i, x in enumerate(r.iterRecords())
                if x.GEOID == "06065" and x.NAME == "Riverside"
            ]
            g = shape(r.shape(i).__geo_interface__)
            a, b, c, d = g.bounds
            require(
                g.is_valid
                and not g.is_empty
                and -119 < a < c < -113
                and 32 < b < d < 35,
                "geometry",
            )
            print(g.geom_type, g.bounds)
    if (DATA / "raw/mobile.csv").exists():
        with (DATA / "raw/mobile.csv").open() as f:
            for _ in range(11):
                next(f)
            rows = list(csv.DictReader(f))
        require(
            len(rows) == len({(r["Vehicle Category"], r["Fuel"]) for r in rows}),
            "duplicate vehicle",
        )
        for r in rows:
            require(
                r["Region"] == "Riverside"
                and r["Calendar Year"] == "2023"
                and r["Model Year"] == r["Speed"] == "Aggregate",
                "scenario",
            )
            for size in ("PM10", "PM2.5"):
                run, idle, start, ex, tire, brake, total = [
                    number(r[size + "_" + k])
                    for k in (
                        "RUNEX",
                        "IDLEX",
                        "STREX",
                        "TOTEX",
                        "PMTW",
                        "PMBW",
                        "TOTAL",
                    )
                ]
                require(
                    max(abs(run + idle + start - ex), abs(ex + tire + brake - total))
                    < D("1e-10"),
                    "process sum",
                )
                if r["Fuel"] == "Electricity":
                    require(ex == 0, "electric exhaust")
        print(
            "Mobile rows",
            len(rows),
            "miles/year",
            sum(number(r["Total VMT"]) for r in rows),
        )


if __name__ == "__main__":
    verify()
    if "--extract" in sys.argv:
        extract()
        verify()
    if "--manifest" not in sys.argv:
        with (DATA / "processed/pilot.csv").open() as f:
            check(
                list(csv.DictReader(f)),
                json.loads((DATA / "processed/context.json").read_text()),
            )
        optional()
