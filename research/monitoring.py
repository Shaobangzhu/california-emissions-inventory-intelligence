"""Build only the reviewed Riverside page-2 snapshot. No network during validation."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api/src"))
from ceii import monitor_archive as archive  # noqa: E402

# Crosswalk sources, keyed by the lettered location printed on the district page.
CROSSWALK = {
    "Metropolitan Riverside County 1": ("Rubidoux", "33144.html"),
    "Metropolitan Riverside County 3": ("Mira Loma", "33165.html"),
    "Lake Elsinore Area": ("Lake Elsinore", "lakeelsinore.pdf"),
    "Banning/San Gorgonio Pass": ("Banning", "banning-airport.pdf"),
    "Coachella Valley 1**": ("Palm Springs", "33137.html"),
    "Coachella Valley 3**": ("Mecca", "33033.html"),
}
EMPTY = {"Temecula Valley", "Coachella Valley 2**"}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def reading(days, peak, mean):
    if not any((days, peak, mean)):
        return {"state": "unreported"}
    require(bool(re.fullmatch(r"[1-9]\d{0,2}", days)) and int(days) <= 365, "days")
    for token in (peak, mean):
        require(
            bool(re.fullmatch(r"\d{1,4}(?:\.\d{1,2})?", token)),
            "invalid or suppressed concentration",
        )
    require(Decimal(mean) <= Decimal(peak), "mean exceeds peak")
    return {"state": "reported", "days": int(days), "mean": mean, "peak": peak}


def parse(words):
    # PDF points, upper left origin. Each pollutant has five fields, including
    # exceedance columns which must never slide into a missing statistic.
    rows = {}
    ids = set()
    for i in range(8):
        y = 295.2 + 9.37 * i
        line = sorted((x, word) for x, top, _, _, word, *_ in words if abs(top - y) < 1)

        def field(left, right):
            return " ".join(w for x, w in line if left <= x < right)

        name, aqs = field(40, 140), field(140, 180)
        require(
            name not in rows and aqs not in ids and re.fullmatch(r"06065\d{4}", aqs),
            "duplicate or invalid identity",
        )
        ids.add(aqs)
        values = []
        for start, end, spans in [
            (183, 386, [(197, 205), (236, 245), (359, 368)]),
            (387, 602, [(401, 409), (441, 450), (573, 582)]),
        ]:
            result = reading(*(field(*span) for span in spans))
            require(
                (result["state"] == "reported") == bool(field(start, end)),
                "shifted column",
            )
            values.append(result)
        require(
            (name in EMPTY) == all(v["state"] == "unreported" for v in values),
            "coverage changed",
        )
        rows[name] = (aqs, *values)
    require(set(rows) == set(CROSSWALK) | EMPTY, "unexpected district group")
    return rows


def coordinates(site, annual, name):
    require(
        name in site["Local Site Name"]
        and date.fromisoformat(site["Site Established Date"]) <= date(2023, 1, 1)
        and (
            not site["Site Closed Date"]
            or date.fromisoformat(site["Site Closed Date"]) >= date(2023, 12, 31)
        ),
        "site vintage or name",
    )
    keys = ("Latitude", "Longitude", "Datum")
    point = tuple(site[k] for k in keys)
    require(annual == {point}, "annual location mismatch")
    lat, lon, datum = point
    require(
        datum in ("NAD83", "WGS84")
        and 33 < Decimal(lat) < 35
        and -118 < Decimal(lon) < -114,
        "coordinate or datum",
    )
    return {"lat": lat, "lon": lon, "datum": datum}


def csv_rows(raw, member, id_column):
    with ZipFile(io.BytesIO(raw)) as z, z.open(member) as stream:
        for r in csv.DictReader(io.TextIOWrapper(stream, encoding="latin1")):
            if r["State Code"] + r["County Code"] == "06065":
                yield "06065" + r[id_column], r


def build(raw):
    import pymupdf
    import shapefile
    from shapely.geometry import Point, shape

    page = pymupdf.open(stream=raw["table.pdf"], filetype="pdf")[1]
    text = page.get_text()
    require(
        all(
            t in text
            for t in (
                "2023 AIR QUALITY",
                "RIVERSIDE COUNTY",
                "µg/m3",
                "PM10 statistics",
                "PM2.5 statistics",
                "Annual Arithmetic Mean",
            )
        ),
        "table edition or units",
    )
    rows = parse(page.get_text("words"))
    sites = {}
    for key, site in csv_rows(raw["sites.zip"], "aqs_sites.csv", "Site Number"):
        require(key not in sites, "duplicate AQS site")
        sites[key] = site
    points = {}
    for key, r in csv_rows(
        raw["annual.zip"], "annual_conc_by_monitor_2023.csv", "Site Num"
    ):
        if r["Parameter Code"] in {"81102", "88101"}:
            require(r["Year"] == "2023", "annual vintage")
            points.setdefault((key, r["Parameter Code"]), set()).add(
                (r["Latitude"], r["Longitude"], r["Datum"])
            )

    with ZipFile(io.BytesIO(raw["county.zip"])) as z:
        prefix = "tl_2023_us_county."
        require(b"GCS_North_American_1983" in z.read(prefix + "prj"), "county datum")
        with shapefile.Reader(
            **{k: io.BytesIO(z.read(prefix + k)) for k in ("shp", "shx", "dbf")}
        ) as reader:
            (idx,) = [
                i
                for i, r in enumerate(reader.iterRecords())
                if r.GEOID == "06065" and r.NAME == "Riverside"
            ]
            county = shape(reader.shape(idx).__geo_interface__)
    simple = county.simplify(0.001, preserve_topology=True)
    require(
        county.is_valid
        and simple.is_valid
        and simple.geom_type == "Polygon"
        and not simple.interiors
        and county.hausdorff_distance(simple) <= 0.001,
        "geometry",
    )
    stations = []
    for area, (name, record) in CROSSWALK.items():
        aqs, coarse, fine = rows[area]
        doc = raw[record]
        identity = (
            doc.decode("latin1")
            if record.endswith(".html")
            else pymupdf.open(stream=doc, filetype="pdf")[2].get_text()
        )
        require(aqs in identity and name in identity, "crosswalk mismatch")
        point = coordinates(sites[aqs], points[aqs, "81102"], name)
        if fine["state"] == "reported":
            coordinates(sites[aqs], points[aqs, "88101"], name)
        location = Point(float(point["lon"]), float(point["lat"]))
        require(
            county.contains(location) and simple.contains(location), "outside county"
        )
        stations.append(
            dict(
                aqs=aqs,
                name=name,
                area=area,
                record=record,
                pm10=coarse,
                pm25=fine,
                **point,
            )
        )
    return {
        "year": 2023,
        "geoid": "06065",
        "unit": "µg/m³",
        "registry": archive.REGISTRY,
        "county_sha256": archive.COUNTY,
        "boundary": list(simple.exterior.coords),
        "sites": stations,
    }


def acquire():
    folder = archive.DATA / "raw/monitoring-2023"
    folder.mkdir(exist_ok=True, parents=True)
    for rec in archive.registry(archive.DATA):
        target = folder / rec["file"]
        if not target.exists():
            start = datetime.now(timezone.utc).isoformat()
            with urllib.request.urlopen(rec["canonical"], timeout=60) as response:
                require(response.url == rec["final"], "redirect changed")
                body = response.read()
            with target.open("xb") as out:
                out.write(body)
            with Path(str(target) + ".json").open("x") as meta:
                json.dump(
                    dict(
                        rec,
                        retrieved=start,
                        sha256=hashlib.sha256(body).hexdigest(),
                        bytes=len(body),
                    ),
                    meta,
                )
        archive.checked(target, rec["sha256"], rec["bytes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["acquire", "validate", "build", "verify"])
    args = parser.parse_args()
    if args.action == "acquire":
        acquire()
        return
    data = build(archive.originals(archive.DATA))
    payload = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    pin = hashlib.sha256(payload).hexdigest()
    print(pin)
    require(pin == archive.VERSION, "unreviewed projection")
    if args.action == "validate":
        return
    output = archive.artifact(archive.DATA)
    if args.action == "build" and not output.exists():
        output.parent.mkdir(exist_ok=True, parents=True)
        with output.open("xb") as out:
            out.write(payload)
    require(archive.verify(pin) == payload, "projection mismatch")


if __name__ == "__main__":
    main()
