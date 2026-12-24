"""Real candidate only. Exercise loopback HTTP against independent SQL and Decimal margins."""

import argparse
import csv
import io
import json
import socket
import threading
import time
from contextlib import contextmanager
from decimal import Decimal as D
from decimal import localcontext
from http.client import HTTPConnection

import uvicorn
from ceii.estimation.storage import SQL
from ceii.inventory.analytics import analyze
from ceii.local_db import connection
from ceii.monitor_archive import VERSION
from ceii.preview import monitor, preview
from sqlalchemy import text

BASE = "/api/v1/inventory/"
P = "published_factor"
E = "engineering_equation"
C = "published cells"
T = "printed totals"
TARGETS = {
    T: ("8031.90", "1205.14"),
    C: ("8031.92", "1205.15"),
    P: ("8063.580330", "1209.889787"),
    E: ("8063.441886", "1209.869014"),
}
LOCAL = {C: "52.912255", P: "53.195417", E: "53.195384"}


def require(ok, key):
    if not ok:
        raise ValueError(f"Acceptance mismatch in {key}")


def demo_reader(args):
    version = args.dataset + "." + args.run
    air = "/api/v1/monitoring/"

    def get(url, status=200, pin=None):
        client = HTTPConnection("127.0.0.1", args.demo_port, timeout=8)
        header = "Monitoring-Version" if url.startswith(air) else "Inventory-Version"
        expected = VERSION if url.startswith(air) else version
        try:
            client.request("GET", url, headers={header: pin or expected})
            response = client.getresponse()
            require(
                response.status == status
                and response.getheader("Cache-Control") == "no-store",
                url,
            )
            result = json.loads(response.read())
            if status == 200 and url.startswith("/api/"):
                require(
                    result["mode"] == "private_demo"
                    and result["version"] == expected
                    and result["publication_authorized"] is False,
                    url,
                )
                if url.startswith(BASE):
                    require(
                        result["dataset"] == args.dataset and result["run"] == args.run,
                        url,
                    )
                    return result.get("rows", result)
            return result
        finally:
            client.close()

    get(air + "status")
    expected = monitor(VERSION).model_dump(mode="json")
    require(
        get(air + "stations") == dict(expected, mode="private_demo"),
        "station projection",
    )
    for path, wrong in (
        (air + "stations", "0" * 64),
        (BASE + "summary", "0" * 64 + "." + "1" * 64),
    ):
        require(get(path, 409, wrong) == {"error": "version_conflict"}, path)
        require(get(path, 422, "invalid") == {"error": "invalid_request"}, path)
    for ext in ("csv", "json"):
        require(
            get("/api/v1/exports/inventory." + ext, 403)
            == {"error": "exports_disabled"},
            ext,
        )
    require(
        {row["role"] for row in get(BASE + "sources")}
        == {"method", "pilot", "context"},
        "lineage",
    )
    return get


@contextmanager
def loopback(args, *, monitoring=None):
    if args.demo_port is not None:
        yield demo_reader(args)
        return
    app = preview(args.dataset, args.run, monitoring)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(
            uvicorn.Config(app, access_log=False, proxy_headers=False)
        )
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
        thread.start()
        try:
            limit = time.monotonic() + 10
            while not server.started:
                require(time.monotonic() < limit and thread.is_alive(), "startup")
                time.sleep(0.02)
            port = sock.getsockname()[1]
            version = args.dataset + "." + args.run

            def get(url, *, envelope=False):
                client = HTTPConnection("127.0.0.1", port, timeout=8)
                try:
                    air = url.startswith("/api/v1/monitoring/")
                    headers = (
                        {"Monitoring-Version": monitoring}
                        if air
                        else {"Inventory-Version": version}
                    )
                    client.request("GET", url, headers=headers)
                    response = client.getresponse()
                    require(response.status == 200, url)
                    raw = response.read().decode()
                    if url.endswith(".csv"):
                        return list(csv.DictReader(io.StringIO(raw)))
                    result = json.loads(raw)
                    if url.startswith(BASE):
                        require(
                            result["version"] == version
                            and result["publication_authorized"] is False,
                            url,
                        )
                        return result if envelope else result.get("rows", result)
                    return result
                finally:
                    client.close()

            yield get
        finally:
            server.should_exit = True
            thread.join(10)
            require(not thread.is_alive(), "shutdown")


def inspect(args, get):
    with connection() as db:
        q = analyze(db, args.dataset)
        reports = {k: db.execute(text(sql), vars(args)).all() for k, sql in SQL.items()}
        facts = db.execute(
            text("SELECT * FROM calculated_cell WHERE dataset=:dataset AND run=:run"),
            vars(args),
        ).all()
        cells = db.execute(
            text("SELECT * FROM published_cell WHERE dataset=:dataset"), vars(args)
        ).all()
        totals = db.execute(
            text("SELECT * FROM region_input WHERE dataset=:dataset"), vars(args)
        ).all()
    require((len(facts), len(cells), len(totals)) == (480, 16, 4), "facts")
    require(
        get("/health") == {"status": "live"} and get("/ready") == {"status": "ready"},
        "probes",
    )
    for endpoint in ("status", "metadata", "methodology", "sources"):
        get(BASE + endpoint)
    allocations = {
        (r["basin"], r["district"], r["road"]): r["allocated"] for r in q["q03"]
    }
    published_roads = {(r["pollutant"], r["road"]): r for r in q["q06"]}
    baseline = {
        (r.path, r.pollutant, r.basin, r.district, r.road): r
        for r in reports["q08"]
        if r.scenario == "baseline"
    }
    margins = {}
    for endpoint, count in [
        ("summary", 8),
        ("roads", 24),
        ("regions", 32),
        ("cells", 64),
    ]:
        rows = get(BASE + endpoint)
        require(len(rows) == count, endpoint)
        for r in rows:
            b, size, x, y, z = (
                r[k] for k in ("basis", "pollutant", "basin", "district", "road")
            )
            key = b, size, x, y, z
            series = (
                cells
                if b == C
                else totals
                if b == T
                else [f for f in facts if f.path == b and f.scenario == "baseline"]
            )

            def matches(a, d, road, x=x, y=y, z=z):
                return (not x or (a, d) == (x, y)) and (not z or z == road)

            def mass(f, size=size):
                return f.pm10 if size == "PM10" else f.pm25

            county = sum(map(mass, series))
            group = sum(
                mass(f)
                for f in series
                if matches(f.basin, f.district, getattr(f, "road", None))
            )
            activity = sum(v for k, v in allocations.items() if matches(*k))
            require(
                key not in margins
                and group == D(r["mass"])
                and county == D(r["county_mass"])
                and activity == D(r["annual_vmt_million"]),
                key,
            )
            margins[key] = group
            share = 100 * group / county
            require(
                abs(share - D(r["contribution_pct"])) < D("1e-12")
                and abs(share - 100 * activity / 23400 - D(r["difference_points"]))
                < D("1e-12"),
                "shares",
            )
            require(
                r["ranking"]
                == 1
                + sum(
                    D(t["mass"]) > group
                    for t in rows
                    if (t["basis"], t["pollutant"]) == (b, size)
                ),
                "rank",
            )
            if b in (P, E):
                require(
                    baseline[key].mass == group
                    and baseline[key].annual_vmt_million == activity,
                    "Q08",
                )
            if endpoint == "summary":
                target = TARGETS[b][int(size != "PM10")]
                require(
                    format(group, ".2f" if b in (C, T) else ".6f") == target, target
                )
            if endpoint == "roads" and b == C:
                require(published_roads[size, z]["mass"] == group, "Q06")
            if endpoint == "roads" and size == "PM10" and z == "Local":
                require(format(D(r["contribution_pct"]), ".6f") == LOCAL[b], "Local")
    # The cells endpoint carries only CEII executions. Use the source table
    # directly as the independent reference for cell-level comparisons.
    for cell in cells:
        for size, value in (("PM10", cell.pm10), ("PM2.5", cell.pm25)):
            margins[C, size, cell.basin, cell.district, cell.road] = value
    differences = {
        (r.path, r.basis, r.pollutant, r.basin, r.district, r.road): r
        for r in reports["q09"]
    }
    for grain, n in [("county", 12), ("region", 48), ("road", 24), ("cell", 96)]:
        comparisons = get(BASE + "comparisons?grain=" + grain)
        require(len(comparisons) == n, grain)
        for r in comparisons:
            path, basis = r["path"], r["basis"]
            dims = tuple(r[k] for k in ("pollutant", "basin", "district", "road"))
            a = margins[(r["value_basis"], *dims)]
            ref = margins[(basis, *dims)]
            require(
                a == D(r["calculated"])
                and ref == D(r["reference"])
                and a - ref == D(r["signed"])
                and abs(a - ref) == D(r["absolute"])
                and abs(100 * (a - ref) / ref - D(r["relative_pct"])) < D("1e-12"),
                "comparison",
            )
            if path is None:
                require(
                    basis == T
                    and r["value_basis"] == C
                    and r["result"]
                    == ("VERIFIED" if a == ref else "CONSISTENT_WITH_ROUNDING"),
                    "display precision",
                )
            elif basis != P:
                require(differences.pop((path, basis, *dims)).signed == a - ref, "Q09")
            if path == P and basis == T and dims[:2] == ("PM10", "MD"):
                expected = "-14.634974" if dims[2] == "MOJ" else "19.770967"
                require(format(D(r["relative_pct"]), ".6f") == expected, "MD")
    require(not differences, "Q09 coverage")
    for api, sql in zip(get(BASE + "factors"), reports["q10"], strict=True):
        require(
            (
                api["basin"],
                api["district"],
                api["road"],
                D(api["equation"]),
                D(api["published"]),
            )
            == (sql.basin, sql.district, sql.road, sql.equation, sql.published),
            "Q10",
        )
    variants = get(BASE + "sensitivity")
    require(
        len(variants) == 56
        and len({(r["path"], r["scenario"]) for r in variants}) == 28,
        "variants",
    )
    for api, sql in zip(variants, reports["q11"], strict=True):
        size = api["pollutant"]

        def total(case, size=size, api=api):
            return sum(
                f.pm10 if size == "PM10" else f.pm25
                for f in facts
                if f.path == api["path"] and f.scenario == case
            )

        a, ref = total(api["scenario"]), total("baseline")
        require(
            (api["path"], api["scenario"], size)
            == (sql.path, sql.scenario, sql.pollutant)
            and D(api["mass"]) == a == sql.mass
            and D(api["reference"]) == ref == sql.reference
            and D(api["signed"]) == a - ref
            and D(api["absolute"]) == abs(a - ref)
            and abs(D(api["relative_pct"]) - 100 * (a - ref) / ref) < D("1e-12"),
            "Q11",
        )
    findings = get(BASE + "quality")
    require(
        len(findings) == 30
        and {r["code"] for r in findings if r["result"] == "UNRESOLVED"}
        == {"T13 Major", "T13 Total"},
        "LT/ED",
    )
    for api, sql in zip(findings, reports["q12"], strict=True):
        require(
            all(
                api[k] == getattr(sql, k)
                for k in ("code", "scope", "detail", "result", "unit")
            )
            and (D(api["evidence"]) if api["evidence"] is not None else None)
            == sql.evidence,
            "Q12",
        )
    if args.demo_port is not None:
        print(
            "Verified private demo inventory, projection, version conflicts and disabled exports."
        )
        return
    prefix = "/api/v1/exports/inventory."
    wire = get(prefix + "json")
    require(len(wire) == 16, "export bounds")
    for row, record in zip(get(prefix + "csv"), wire, strict=True):
        require(
            list(row) == list(record)
            and row
            == {
                k: str(v).lower() if isinstance(v, bool) else str(v)
                for k, v in record.items()
            }
            and row["geoid"] == "06065"
            and row["dataset"] == args.dataset
            and row["run"] == args.run,
            "export",
        )
        require(
            D(row["calculated"])
            == margins[row["path"], row["pollutant"], None, None, row["road"]],
            "export mass",
        )
    print(
        "Verified 8 county, 24 road, 32 regional, 64 cell rows, 180 comparisons, 16 factors, 56 responses, 30 findings and 16 export pairs."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument(
        "--demo-port",
        type=int,
        help="Check private Compose on loopback instead of preview",
    )
    args = parser.parse_args()
    with localcontext() as ctx, loopback(args) as get:
        ctx.prec = 100
        inspect(args, get)
