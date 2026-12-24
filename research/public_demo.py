"""Build or verify one offline Riverside review candidate through the guarded preview."""

import argparse
import hashlib
import json
import os
import re
from decimal import Decimal as D
from decimal import localcontext

from monitoring import archive, reading, require

# Reviewed selections in README.md and data/README.md. Never infer pins from status.
DATASET = "bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a"
RUN = "2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c"
SCOPE = "riverside-2023-public-1"
P, E = "published_factor", "engineering_equation"
MASS, VMT = "US short tons/year", "million VMT/year"
SIZES = ("PM10", "PM2.5")
ROADS = ("Freeway", "Major", "Collector", "Local")
REGIONS = (("MD", "MOJ"), ("MD", "SC"), ("SC", "SC"), ("SS", "SC"))
SITES = {
    "060658001": "Rubidoux",
    "060658005": "Mira Loma",
    "060659001": "Lake Elsinore",
    "060650012": "Banning",
    "060655001": "Palm Springs",
    "060652005": "Mecca",
}
PARAMETERS = {
    "S01": ("activity", VMT),
    "S02": ("weight", "US tons/vehicle"),
    "S03_local": ("Local silt", "g/m²"),
    "S04": ("wet days", "days/year"),
}


def number(token, *, signed=False):
    require(
        isinstance(token, str)
        and re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,100})?(?:E-\d{1,2})?", token),
        "decimal",
    )
    value = D(token)
    require(signed or value >= 0, "negative value")
    return value


def index(rows, keys, *fields):
    result = {tuple(row[k] for k in fields): row for row in rows}
    require(
        len(result) == len(rows) and set(result) == set(keys),
        "duplicate or missing rows",
    )
    return result


def expect(row, **fields):
    for key, value in fields.items():
        require(
            type(row[key]) is type(value) and row[key] == value, f"unexpected {key}"
        )


def monitoring(air):
    expect(air, unit="µg/m³", registry=archive.REGISTRY, county_sha256=archive.COUNTY)
    by_id = index(air["sites"], [(key,) for key in SITES], "aqs")
    sites = []
    for key, name in SITES.items():
        site = by_id[key,]
        expect(site, name=name)
        lon, lat = number(site["lon"], signed=True), number(site["lat"])
        require(-118 < lon < -114 and 33 < lat < 35, "site extent")
        item = {
            "aqs": key,
            "name": name,
            "lon": str(round(lon, 2)),
            "lat": str(round(lat, 2)),
        }
        for field in ("pm10", "pm25"):
            obs = site[field]
            if field == "pm25" and name in ("Lake Elsinore", "Banning", "Mecca"):
                require(obs == {"state": "unreported"}, "expected blank")
                item[field] = {"state": "unreported"}
            else:
                expect(obs, state="reported")
                require(type(obs["days"]) is int, "days")
                if name == "Banning":
                    expect(obs, days=58)
                item[field] = reading(str(obs["days"]), obs["peak"], obs["mean"])
        sites.append(item)
    require(len({(s["lat"], s["lon"]) for s in sites}) == 6, "coincident sites")
    ring = []
    for x, y in air["boundary"]:
        require(-118 < x < -114 and 33 < y < 35, "county extent")
        ring.append([round(x, 3), round(y, 3)])
    require(
        4 <= len(ring) <= 512
        and ring[0] == ring[-1]
        and len(set(map(tuple, ring))) == len(ring) - 1,
        "county outline",
    )
    return {"unit": air["unit"], "sites": sites, "boundary": ring}


def percent(token, expected):
    # Match the existing SQL acceptance margin in percentage points.
    require(abs(number(token, signed=True) - expected) <= D("1e-12"), "percentage")
    return token


def difference(row, value):
    expect(row, unit=MASS, zero_reference=False)
    ref = number(row["reference"])
    change = number(row[value]) - ref
    require(
        ref > 0
        and number(row["signed"], signed=True) == change
        and number(row["absolute"]) == abs(change),
        "difference",
    )
    return {
        "reference": row["reference"],
        "signed": row["signed"],
        "relative_pct": percent(row["relative_pct"], 100 * change / ref),
    }


def experiments(rows, baseline, miles):
    by_id = {r["scenario"]: r for r in rows}
    require(len(by_id) == len(rows), "duplicate scenario")
    selected = []
    for family, (parameter, unit) in PARAMETERS.items():
        original = None
        for sign, suffix in [(-1, "_minus"), (1, "_plus")]:
            scenario = family + suffix
            require(scenario in by_id, "missing scenario")
            row = by_id[scenario]
            expect(
                row,
                parameter=parameter,
                parameter_unit=unit,
                grain="county",
                path=E,
                baseline="baseline",
                pollutant="PM10",
                applicable=True,
                result="RESPONSE",
            )
            start, end = number(row["original"]), number(row["modified"])
            require(
                start > 0 and (original is None or start == original), "scenario input"
            )
            original = start
            wet = family == "S04"
            require(end == start + sign * (10 if wet else start / 10), "perturbation")
            if wet:
                require(0 < end <= 365, "wet days")
            if family == "S01":
                require(start == miles, "scenario activity")
                percent(row["relative_pct"], sign * 10)
            require(
                number(row["reference"]) == baseline
                and (number(row["mass"]) - baseline) * sign * (-1 if wet else 1) > 0,
                "scenario baseline or response",
            )
            selected.append(
                {
                    "scenario": scenario,
                    "parameter_unit": unit,
                    "original": row["original"],
                    "modified": row["modified"],
                    "mass": row["mass"],
                    **difference(row, "mass"),
                }
            )
    return selected


def estimates(size, total, roads, comparisons):
    expect(
        total,
        grain="county",
        basis=P,
        path=P,
        scenario="baseline",
        basin=None,
        district=None,
        road=None,
    )
    mass, miles = number(total["mass"]), number(total["annual_vmt_million"])
    require(mass == number(total["county_mass"]) > 0 and miles > 0, "county totals")
    classes = [roads[size, name] for name in ROADS]
    require(
        sum(number(r["mass"]) for r in classes) == mass
        and sum(number(r["annual_vmt_million"]) for r in classes) == miles,
        "road margins",
    )
    published = []
    for r in classes:
        expect(
            r,
            grain="road",
            basis=P,
            path=P,
            scenario="baseline",
            basin=None,
            district=None,
        )
        m, v = number(r["mass"]), number(r["annual_vmt_million"])
        factor = number(r["pm10_lb_per_million_vmt"])
        require(number(r["county_mass"]) == mass, "road denominator")
        if size == "PM10":
            require(v * factor == 2000 * m, "factor conversion")
        else:
            coarse = roads["PM10", r["road"]]
            require(
                v == number(coarse["annual_vmt_million"])
                and factor == number(coarse["pm10_lb_per_million_vmt"])
                and abs(m - number(coarse["mass"]) * 343 / 2286) < D("1e-42"),
                "Profile 471",
            )
        expect(r, ranking=1 + sum(number(other["mass"]) > m for other in classes))
        activity, share = 100 * v / miles, 100 * m / mass
        published.append(
            {
                "road": r["road"],
                "mass": r["mass"],
                "annual_vmt_million": r["annual_vmt_million"],
                "ranking": r["ranking"],
                "activity_pct": percent(r["activity_pct"], activity),
                "contribution_pct": percent(r["contribution_pct"], share),
                "difference_points": percent(r["difference_points"], share - activity),
            }
        )
    checks = []
    for basin, district in (*REGIONS, (None, None)):
        r = comparisons[size, basin, district]
        expect(
            r,
            grain="region" if basin else "county",
            road=None,
            path=P,
            scenario="baseline",
            value_basis=P,
            basis="printed totals",
        )
        checks.append(
            {
                "basin": basin,
                "district": district,
                "calculated": r["calculated"],
                **difference(r, "calculated"),
            }
        )
    for key in ("calculated", "reference"):
        require(
            sum(number(r[key]) for r in checks[:-1]) == number(checks[-1][key]),
            "regional margins",
        )
    require(number(checks[-1]["calculated"]) == mass, "county comparison")
    return {
        "annual_vmt_million": total["annual_vmt_million"],
        "roads": sorted(published, key=lambda r: r["ranking"]),
        "checks": [*checks[:2], checks[-1]],
    }


def project(get):
    def read(kind, path):
        obj = get(f"/api/v1/{kind}/{path}", envelope=True)
        expect(obj, mode="local_preview", publication_authorized=False)
        if kind == "inventory":
            expect(obj, dataset=DATASET, run=RUN, version=DATASET + "." + RUN)
        else:
            expect(obj, version=archive.VERSION)
        if path != "status":
            expect(obj, geoid="06065", year=2023)
        return obj

    def report(path):
        obj = read("inventory", path)
        expect(
            obj,
            county="Riverside",
            unit=MASS,
            activity_unit=VMT,
            edition="September 2026",
            engine="prd-1",
            contract="riverside-1",
            policy="decimal50-even-1",
            computation="VERIFIED",
            category="Uncontrolled primary entrained paved road dust",
        )
        return obj["rows"]

    read("inventory", "status")
    read("monitoring", "status")
    with localcontext() as ctx:
        ctx.prec = 110
        air = monitoring(read("monitoring", "stations"))
        totals = index(report("summary?path=" + P), [(s,) for s in SIZES], "pollutant")
        roads = index(
            report("roads?path=" + P),
            [(s, n) for s in SIZES for n in ROADS],
            "pollutant",
            "road",
        )
        comparisons = {}
        for grain, pairs in (("region", REGIONS), ("county", [(None, None)])):
            matches = report(
                "comparisons?path=" + P + "&basis=printed%20totals&grain=" + grain
            )
            comparisons.update(
                index(
                    matches,
                    [(s, *pair) for s in SIZES for pair in pairs],
                    "pollutant",
                    "basin",
                    "district",
                )
            )
        (baseline,) = report("summary?path=" + E + "&pollutant=PM10")
        expect(
            baseline,
            basis=E,
            path=E,
            grain="county",
            scenario="baseline",
            pollutant="PM10",
            basin=None,
            district=None,
            road=None,
        )
        miles = number(baseline["annual_vmt_million"])
        require(
            number(baseline["mass"]) == number(baseline["county_mass"]) > 0
            and miles == number(totals["PM10",]["annual_vmt_million"]),
            "equation baseline",
        )
        return {
            "geoid": "06065",
            "year": 2023,
            "monitoring": air,
            "unit": MASS,
            "activity_unit": VMT,
            "basis": P,
            "estimates": {
                s: estimates(s, totals[s,], roads, comparisons) for s in SIZES
            },
            "local_pm10_lb_per_million_vmt": roads["PM10", "Local"][
                "pm10_lb_per_million_vmt"
            ],
            "engineering_pm10": experiments(
                report("sensitivity?path=" + E + "&pollutant=PM10"),
                number(baseline["mass"]),
                miles,
            ),
        }


def encode(obj):
    return (
        json.dumps(
            obj,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    ).encode()


def save(root, candidate, expected=None):
    raw = encode(candidate)
    digest = hashlib.sha256(raw).hexdigest()
    require(expected is None or digest == expected, "candidate digest mismatch")
    record = encode(
        {
            "scope": SCOPE,
            "dataset": DATASET,
            "run": RUN,
            "monitoring": archive.VERSION,
            "sha256": digest,
        }
    )
    require(root.resolve() == root, "redirected publication directory")
    if expected is None:
        root.mkdir(mode=0o700, exist_ok=True)
    for name, content in [
        (digest + ".json", raw),
        ("review-" + digest + ".json", record),
    ]:
        path = root / name
        if expected is None and not path.exists() and not path.is_symlink():
            with os.fdopen(
                os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
            ) as out:
                out.write(content)
        require(
            not path.is_symlink() and path.is_file() and path.read_bytes() == content,
            "missing or changed candidate or review record",
        )
    return digest


def regression(candidate):
    # Display references only. Never supply calculated or published values.
    for size, mass, printed, pct in [
        ("PM10", "8063.580330", "8031.90", "0.3944"),
        ("PM2.5", "1209.889787", "1205.14", "0.3941"),
    ]:
        a, b, county = candidate["estimates"][size]["checks"]
        require(
            round(D(county["calculated"]), 6) == D(mass)
            and county["reference"] == printed
            and round(D(county["relative_pct"]), 4) == D(pct),
            "county regression",
        )
        if size == "PM10":
            (local,) = [
                r for r in candidate["estimates"][size]["roads"] if r["road"] == "Local"
            ]
            require(
                D(local["activity_pct"]) == 7
                and round(D(local["contribution_pct"]), 1) == D("53.2"),
                "Local regression",
            )
            require(
                [round(D(x["relative_pct"]), 2) for x in (a, b)]
                == [D("-14.63"), D("19.77")],
                "MD regression",
            )


if __name__ == "__main__":
    from api_acceptance import loopback

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["generate", "verify"])
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    if (args.action == "verify") != (args.digest is not None):
        parser.error("Only verify requires the independently recorded SHA-256")
    pins = argparse.Namespace(dataset=DATASET, run=RUN, demo_port=None)
    with loopback(pins, monitoring=archive.VERSION) as reader:
        result = project(reader)
    regression(result)
    print(save(archive.DATA / "published", result, args.digest))
