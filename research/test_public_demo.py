"""Fictional measurements and equal shares, with the fixed scope and wire identities."""

import json
import tempfile
import unittest
from pathlib import Path

import public_demo as demo


def fixture():
    scope = {
        "mode": "local_preview",
        "publication_authorized": False,
        "year": 2023,
        "geoid": "06065",
    }
    air = dict(
        scope,
        version=demo.archive.VERSION,
        registry=demo.archive.REGISTRY,
        county_sha256=demo.archive.COUNTY,
        unit="µg/m³",
        sites=[],
        boundary=[[-117.70001, 33.4], [-115, 33.4], [-115, 34.5], [-117.70001, 33.4]],
    )
    for i, (key, name) in enumerate(demo.SITES.items()):
        value = {"state": "reported", "days": 58, "mean": "0.00", "peak": "9"}
        fine = (
            {"state": "unreported"}
            if name in ("Banning", "Lake Elsinore", "Mecca")
            else value.copy()
        )
        air["sites"].append(
            {
                "aqs": key,
                "name": name,
                "lat": "33.51234",
                "lon": f"-116.{i}1234",
                "pm10": value,
                "pm25": fine,
                "record": "PRIVATE",
                "datum": "PRIVATE",
            }
        )
    meta = dict(
        scope,
        dataset=demo.DATASET,
        run=demo.RUN,
        version=demo.DATASET + "." + demo.RUN,
        unit=demo.MASS,
        activity_unit=demo.VMT,
        edition="September 2026",
        engine="prd-1",
        contract="riverside-1",
        policy="decimal50-even-1",
        county="Riverside",
        computation="VERIFIED",
        category="Uncontrolled primary entrained paved road dust",
    )
    base = {
        "basis": demo.P,
        "path": demo.P,
        "scenario": "baseline",
        "basin": None,
        "district": None,
        "road": None,
    }
    totals, roads, checks, regions, cases = [], [], [], [], []
    for size, mass in zip(demo.SIZES, (2286, 343)):
        total = dict(
            base,
            grain="county",
            pollutant=size,
            mass=str(4 * mass),
            county_mass=str(4 * mass),
            annual_vmt_million="8000",
        )
        totals.append(total)
        for road in demo.ROADS:
            roads.append(
                dict(
                    total,
                    grain="road",
                    road=road,
                    mass=str(mass),
                    annual_vmt_million="2000",
                    pm10_lb_per_million_vmt="2286",
                    contribution_pct="25",
                    activity_pct="25",
                    difference_points="0",
                    ranking=1,
                    private="PRIVATE",
                )
            )
        check = dict(
            base,
            grain="county",
            basis="printed totals",
            value_basis=demo.P,
            pollutant=size,
            calculated=str(4 * mass),
            reference=str(4 * mass),
            signed="0",
            absolute="0",
            relative_pct="0",
            unit=demo.MASS,
            zero_reference=False,
        )
        checks.append(check)
        for basin, district in demo.REGIONS:
            regions.append(
                dict(
                    check,
                    grain="region",
                    basin=basin,
                    district=district,
                    calculated=str(mass),
                    reference=str(mass),
                )
            )
    equation = dict(totals[0], path=demo.E, basis=demo.E, mass="100", county_mass="100")
    for group, (parameter, unit) in demo.PARAMETERS.items():
        for direction, step in (("plus", 1), ("minus", -1)):
            wet = group == "S04"
            original = 8000 if group == "S01" else 20
            change = step * (-10 if wet else 10)
            cases.append(
                dict(
                    equation,
                    parameter=parameter,
                    parameter_unit=unit,
                    baseline="baseline",
                    applicable=True,
                    result="RESPONSE",
                    scenario=group + "_" + direction,
                    original=str(original),
                    modified=str(original + step * (10 if wet else original // 10)),
                    unit=demo.MASS,
                    zero_reference=False,
                    mass=str(100 + change),
                    reference="100",
                    signed=str(change),
                    absolute="10",
                    relative_pct=str(change),
                    title="PRIVATE",
                )
            )

    def get(url, *, envelope):
        assert envelope
        if "/monitoring/" in url:
            return air
        if "status" in url:
            return meta
        if "summary" in url:
            rows = [equation] if demo.E in url else totals
        elif "comparisons" in url:
            rows = regions if "grain=region" in url else checks
        else:
            rows = roads if "roads" in url else cases
        return dict(meta, rows=rows)

    return get, air, meta, roads, regions, cases


class PublicReview(unittest.TestCase):
    def test_allowlist_zero_blank_and_stable_order(self):
        get, air, _, roads, regions, cases = fixture()
        candidate = demo.project(get)
        self.assertEqual(
            set(candidate),
            {
                "year",
                "geoid",
                "monitoring",
                "estimates",
                "engineering_pm10",
                "local_pm10_lb_per_million_vmt",
                "unit",
                "activity_unit",
                "basis",
            },
        )
        sites = candidate["monitoring"]["sites"]
        self.assertEqual(set(sites[0]), {"aqs", "name", "lat", "lon", "pm10", "pm25"})
        self.assertEqual(sites[0]["pm25"]["mean"], "0.00")
        self.assertEqual(sites[-1]["pm25"], {"state": "unreported"})
        self.assertEqual(sites[0]["lat"], "33.51")
        report = candidate["estimates"]["PM10"]
        self.assertEqual(len(report["checks"]), 3)
        self.assertEqual(
            set(report["roads"][0]),
            {
                "road",
                "mass",
                "annual_vmt_million",
                "activity_pct",
                "contribution_pct",
                "difference_points",
                "ranking",
            },
        )
        raw = demo.encode(candidate)
        for token in (
            "PRIVATE",
            demo.RUN,
            demo.DATASET,
            demo.archive.VERSION,
            "33.51234",
            "registry",
            "record",
            "title",
        ):
            self.assertNotIn(token.encode(), raw)
        for rows in [air["sites"], roads, regions, cases]:
            rows.reverse()
        self.assertEqual(raw, demo.encode(demo.project(get)))
        with self.assertRaisesRegex(ValueError, "county regression"):
            demo.regression(candidate)

    def test_reject_invalid_or_incomplete_inputs(self):
        for mutate in (
            lambda a, m, r, g, c: m.update(dataset="a" * 64),
            lambda a, m, r, g, c: m.update(run="b" * 64),
            lambda a, m, r, g, c: m.update(version="unknown"),
            lambda a, m, r, g, c: m.update(policy="other"),
            lambda a, m, r, g, c: a.update(version="c" * 64),
            lambda a, m, r, g, c: a.update(year=2022),
            lambda a, m, r, g, c: a.update(geoid=6065),
            lambda a, m, r, g, c: m.update(county="Other"),
            lambda a, m, r, g, c: m.update(publication_authorized=True),
            lambda a, m, r, g, c: m.update(unit="kg"),
            lambda a, m, r, g, c: a.update(unit="ppm"),
            lambda a, m, r, g, c: a.update(registry="0" * 64),
            lambda a, m, r, g, c: a["sites"][3]["pm10"].update(days=59),
            lambda a, m, r, g, c: a["sites"][0].update(lat="NaN"),
            lambda a, m, r, g, c: a["sites"].pop(),
            lambda a, m, r, g, c: a["sites"][0].update(aqs=a["sites"][1]["aqs"]),
            lambda a, m, r, g, c: a["sites"][-1]["pm25"].update(mean="0"),
            lambda a, m, r, g, c: a["sites"][0]["pm10"].update(days=366),
            lambda a, m, r, g, c: a["sites"][0]["pm10"].update(mean="10"),
            lambda a, m, r, g, c: a["boundary"].pop(),
            lambda a, m, r, g, c: r.append(r[0]),
            lambda a, m, r, g, c: r[0].update(mass="NaN"),
            lambda a, m, r, g, c: r[0].update(mass="-1"),
            lambda a, m, r, g, c: r[0].update(mass="1"),
            lambda a, m, r, g, c: r[0].update(activity_pct="24.9"),
            lambda a, m, r, g, c: r[0].update(annual_vmt_million="100"),
            lambda a, m, r, g, c: g[0].update(reference="1", calculated="1"),
            lambda a, m, r, g, c: g.pop(),
            lambda a, m, r, g, c: c[0].update(reference="Infinity"),
            lambda a, m, r, g, c: c[0].update(modified="999"),
            lambda a, m, r, g, c: c[0].update(parameter_unit="miles"),
            lambda a, m, r, g, c: c[0].update(original="4000", modified="4400"),
            lambda a, m, r, g, c: c.append(c[0]),
            lambda a, m, r, g, c: c.pop(),
        ):
            get, *inputs = fixture()
            mutate(*inputs)
            with (
                self.subTest(line=mutate.__code__.co_firstlineno),
                self.assertRaises(ValueError),
            ):
                demo.project(get)

    def test_review_record_and_exclusive_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = demo.project(fixture()[0])
            pin = demo.save(root, payload)
            self.assertEqual(pin, demo.save(root, payload, pin))
            record = root / f"review-{pin}.json"
            self.assertEqual(record.stat().st_mode & 0o077, 0)
            self.assertEqual(
                json.loads(record.read_bytes()),
                {
                    "dataset": demo.DATASET,
                    "run": demo.RUN,
                    "monitoring": demo.archive.VERSION,
                    "scope": demo.SCOPE,
                    "sha256": pin,
                },
            )
            record.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                demo.save(root, payload, pin)
            with self.assertRaises(ValueError):
                demo.save(root, payload, "0" * 64)
            file = root / f"{pin}.json"
            file.write_bytes(b"approved")
            with self.assertRaises(ValueError):
                demo.save(root, payload)
            self.assertEqual(file.read_bytes(), b"approved")
