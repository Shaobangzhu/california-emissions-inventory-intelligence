"""Reviewed-edition acceptance oracles only. Never used by the loader or CI."""

from decimal import Decimal as D

from ceii.inventory.analytics import analyze
from ceii.inventory.normalize import normalize
from ceii.inventory.sources import inspect
from ceii.inventory.storage import compare
from ceii.local_db import connection


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"Reviewed target mismatch in {label}")


def main():
    data = normalize(*inspect()[:2])
    with connection() as db:
        compare(db, data)
        reports = analyze(db, data.dataset)
    check(
        [
            data.county[k]
            for k in (
                "million_vmt_year",
                "wet_days",
                "tons",
                "days",
                "k",
                "profile10",
                "profile25",
            )
        ],
        list(map(D, ["23400", "34.9", "2.8", "365", "0.0022", "0.4572", "0.0686"])),
        "county parameters",
    )
    for name, expected in {
        "Freeway": "0.52 0.015 134.36 816.57 122.52",
        "Major": "0.28 0.08 616.36 1993.96 299.19",
        "Collector": "0.13 0.08 616.36 971.52 145.77",
        "Local": "0.07 0.84 5237.43 4249.87 637.67",
    }.items():
        (road,) = [x for x in data.roads if x["road"] == name]
        (factor,) = {
            x["pm10_lb_per_million_vmt"] for x in data.cells if x["road"] == name
        }
        check(
            [
                road["road_fraction"],
                road["silt_g_m2"],
                factor,
                *[x["mass"] for x in reports["q06"] if x["road"] == name],
            ],
            list(map(D, expected.split())),
            name,
        )
    for key, expected in {
        "MD/MOJ": "0.02 188.92 0 28.35 0",
        "MD/SC": "0.02 134.65 0.01 20.20 0",
        "SC/SC": "0.76 6082.83 0 912.69 0.01",
        "SS/SC": "0.20 1625.50 0.01 243.90 0",
    }.items():

        def matches(x, key=key):
            return x["basin"] + "/" + x["district"] == key

        (region,) = [x for x in data.regions if matches(x)]
        check(
            [
                region["region_fraction"],
                *[
                    x[k]
                    for x in reports["q04"]
                    if matches(x)
                    for k in ["printed", "delta"]
                ],
            ],
            list(map(D, expected.split())),
            key,
        )
    check(
        [
            x["allocated"]
            for x in reports["q03"]
            if (x["basin"], x["district"], x["road"]) == ("MD", "MOJ", "Freeway")
        ],
        [D("243.36")],
        "example allocation",
    )
    check(
        [x[k] for x in reports["q05"] for k in ("cell_sum", "printed", "delta")],
        list(map(D, ["8031.92", "8031.90", "0.02", "1205.15", "1205.14", "0.01"])),
        "county masses",
    )
    check(
        [
            f"{x['contribution_pct']:.6f}"
            for x in reports["q06"]
            if x["road"] == "Local"
        ],
        ["52.912255", "52.912086"],
        "Local contribution",
    )
    check(
        [x["category"] for x in reports["q07"]],
        ["display precision"] * 3 + ["limitation", "unresolved"],
        "finding classes",
    )
    print("Reviewed transcription and SQL targets matched", data.dataset)


if __name__ == "__main__":
    main()
