"""Synthetic negative cases only. These never serve as measurement evidence."""

import io
import unittest
from contextlib import redirect_stdout
from itertools import product

from worksheet import FIELDS, REGIONS, ROADS, UNIT, check, verify


class Validation(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(
                zip(
                    FIELDS,
                    [
                        "2023",
                        "06065",
                        "Riverside",
                        *key.split("/"),
                        road,
                        ".25",
                        ".25",
                        ".1",
                        "2",
                        "1",
                        "0",
                        UNIT,
                        "synthetic",
                    ],
                    strict=True,
                )
            )
            for key, road in product(REGIONS, ROADS)
        ]
        self.context = dict(
            profile471=[".1", ".5"],
            million_vmt_year="1",
            wet_days="1",
            days="365",
            tons="2",
            k=".01",
            row_totals={key: ["4", "0"] for key in REGIONS},
            table13_steps=[[], [], [], ["1"] * 5, ["1"] * 4, ["0"] * 5],
        )

    def test_manifest(self):
        verify()

    def test_invalid_measurements(self):
        for key, value in [
            ("published_pm25", "NaN"),
            ("road_fraction", "-1"),
            ("region_fraction", "inf"),
            ("published_pm10", ""),
            ("published_pm10", "suppressed"),
            ("published_pm25", "2"),
            ("region_fraction", "0.1"),
            ("geoid", "6065"),
            ("unit", "kg"),
        ]:
            with (
                self.subTest(key=key, value=value),
                self.assertRaises(ValueError),
                redirect_stdout(io.StringIO()),
            ):
                check([{**self.rows[0], key: value}, *self.rows[1:]], self.context)

    def test_cardinality(self):
        with self.assertRaises(ValueError):
            check(self.rows[:-1], self.context)
        with self.assertRaises(ValueError), redirect_stdout(io.StringIO()):
            check(self.rows[:-1] + self.rows[:1], self.context)

    def test_zero_is_preserved(self):
        output = io.StringIO()
        with redirect_stdout(output):
            check(self.rows, self.context)
        self.assertIn("undefined", output.getvalue())
