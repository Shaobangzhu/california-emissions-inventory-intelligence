import unittest
from copy import deepcopy

from monitoring import CROSSWALK, EMPTY, coordinates, parse, reading


class Monitoring(unittest.TestCase):
    def test_zero_and_blank(self):
        self.assertEqual(reading("1", "0", "0.00")["mean"], "0.00")
        self.assertEqual(reading("", "", ""), {"state": "unreported"})
        for value in ("NA", "--", "*", "0.1x", "NaN", "-2", ""):
            with self.assertRaises(ValueError):
                reading("4", "2", value)

    def test_columns(self):
        words = []
        for i, name in enumerate([*CROSSWALK, *sorted(EMPTY)]):
            line = [(45, name), (150, f"0606599{i:02}")]
            if i < 6:
                line.extend([(199, "12"), (239, "9"), (361, "0.0")])
            words.extend([x, 295.2 + i * 9.37, 0, 0, w] for x, w in line)
        rows = parse(words)
        self.assertEqual(len(rows), 8)
        for index, column, value in [
            (2, 0, 215),
            (3, 0, 274),
            (4, 1, 313),
            (6, 4, "060659900"),
        ]:
            bad = deepcopy(words)
            bad[index][column] = value
            with self.assertRaises(ValueError):
                parse(bad)

    def test_location(self):
        site = {
            "Local Site Name": "Imaginary",
            "Site Established Date": "2001-05-05",
            "Site Closed Date": "",
            "Latitude": "33.5",
            "Longitude": "-116.5",
            "Datum": "WGS84",
        }
        point = {("33.5", "-116.5", "WGS84")}
        self.assertEqual(coordinates(site, point, "Imaginary")["lat"], "33.5")
        for change in [
            {"Site Closed Date": "2023-04-01"},
            {"Site Established Date": "2025-01-01"},
            {"Latitude": "-116.5"},
            {"Datum": "unknown"},
        ]:
            with self.assertRaises(ValueError):
                coordinates(site | change, point, "Imaginary")
