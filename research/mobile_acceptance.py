"""Independent rational check using positional columns in the registered export."""

import csv
import io
import json
from fractions import Fraction as F

from mobile import candidate, read_registered, store
from worksheet import require


def reconcile(rows, report):
    processes = ["RUNEX", "IDLEX", "STREX", "TOTEX", "PMTW", "PMBW", "TOTAL"]
    expected = {}
    for size, start in [("PM10", 23), ("PM2.5", 16)]:
        for index, grain in [(None, "county"), (2, "category"), (5, "fuel")]:
            for name in {"Riverside"} if index is None else {r[index] for r in rows}:
                subset = [r for r in rows if index is None or r[index] == name]
                totals = {
                    p: sum(F(r[start + j]) for r in subset)
                    for j, p in enumerate(processes)
                }
                totals["wear"] = totals["PMTW"] + totals["PMBW"]
                require(
                    abs(totals["TOTAL"] - totals["TOTEX"] - totals["wear"])
                    < len(subset) * F("1e-10"),
                    "Total residual",
                )
                expected[size, grain, name] = totals
    for row in report["rows"]:
        size = row["pollutant"]
        county = next(
            r
            for r in report["rows"]
            if r["pollutant"] == size and r["grain"] == "county"
        )
        denom = F(county["mass"]["TOTAL"])
        require(F(row["county_total"]) == denom, "Denominator")
        for k, v in expected.pop((size, row["grain"], row["name"])).items():
            require(F(row["mass"][k]) == v, "Independent mass")
            require(
                abs(F(row["county_pct"][k]) - 100 * v / denom) < F("1e-70")
                if denom
                else row["county_pct"][k] is None,
                "Independent percentage",
            )
    require(not expected, "Missing group")


if __name__ == "__main__":
    report = candidate()
    source = list(csv.reader(io.StringIO(read_registered()[0].decode())))[12:]
    reconcile(source, report)
    stored = json.loads(store(report).read_bytes())
    reconcile(source, stored)
    print(
        "Verified",
        len(stored["rows"]),
        "groups, 8 measures each, including local replay",
    )
    for row in stored["rows"]:
        if row["grain"] == "county" or row["name"] == "Electricity":
            print(row["pollutant"], row["name"], row["mass"], row["county_pct"]["wear"])
