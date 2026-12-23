"""Source-free artificial inventory and failure cases."""

import csv
import io
import unittest
from decimal import Decimal as D

from mobile import METADATA, PROCESSES, SIZES, analyze, parse
from mobile_acceptance import reconcile


def synthetic():
    header = [
        "Region",
        "Calendar Year",
        "Vehicle Category",
        "Model Year",
        "Speed",
        "Fuel",
        "Total VMT",
    ]
    header += [f"activity{i}" for i in range(9)]
    header += [size + "_" + p for size in reversed(SIZES) for p in PROCESSES]
    header += [f"other{i}" for i in range(38)]
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(header)
    for fuel, values in [
        ("Electricity", [0, 0, 0, 0, 2, 3, 5]),
        ("Diesel", [1, 1, 2, 4, 2, 3, 9]),
    ]:
        writer.writerow(
            ["Riverside", 2023, "Sample", "Aggregate", "Aggregate", fuel]
            + [0] * 10
            + values * 2
            + [0] * 38
        )
    return (
        "\n".join(
            METADATA
            + [
                '"Units: miles/year for Total VMT, tons/year for Emissions, trips/year"',
                "",
                "",
            ]
        )
        + stream.getvalue()
    ).encode()


class Mobile(unittest.TestCase):
    def test_analysis(self):
        rows = parse(synthetic())
        report = {"rows": analyze(rows)}
        reconcile([list(row.values()) for row in rows], report)
        county = next(r for r in report["rows"] if r["grain"] == "county")
        self.assertEqual(county["mass"]["wear"], 10)
        self.assertEqual(county["mass"]["PMTW"], 4)
        self.assertEqual(county["mass"]["PMBW"], 6)
        self.assertEqual(county["county_total"], 14)
        self.assertEqual(county["county_pct"]["TOTAL"], 100)
        county["mass"]["TOTAL"] = D(15)
        with self.assertRaises(ValueError):
            reconcile([list(row.values()) for row in rows], report)

    def test_metadata(self):
        for token in (
            b"v1.0.2",
            b"Riverside",
            b"2023",
            b"Annual",
            b"tons/year",
            b"PM10_PMTW",
            b"PM2.5_TOTAL",
        ):
            with self.subTest(token=token), self.assertRaises(ValueError):
                parse(synthetic().replace(token, b"wrong"))

    def test_invalid(self):
        for key, value in [
            ("Fuel", "Diesel"),
            ("Speed", "45"),
            ("PM10_TOTAL", "NaN"),
            ("PM10_IDLEX", "-1"),
            ("PM10_PMBW", ""),
            ("Total VMT", "Infinity"),
            ("PM10_STREX", "1"),
            ("PM10_PMTW", "2.0000000001"),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                rows = parse(synthetic())
                rows[0][key] = value
                analyze(rows)

    def test_electric(self):
        rows = parse(synthetic())
        rows[0].update(PM10_RUNEX="1", PM10_TOTEX="1", PM10_TOTAL="6")
        with self.assertRaisesRegex(ValueError, "Electric exhaust"):
            analyze(rows)
