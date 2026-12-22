"""Independent reviewed-edition checks against persisted atomic facts and native reports."""

import argparse
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path

from sqlalchemy import text

from ceii.inventory.analytics import query
from ceii.inventory.normalize import normalize
from ceii.inventory.sources import inspect
from ceii.inventory.storage import compare
from ceii.local_db import connection


def require(ok, label):
    if not ok:
        raise ValueError(f"Estimation benchmark failed for {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--run", required=True)
    args = parser.parse_args()
    data = normalize(*inspect()[:2])
    require(data.dataset == args.dataset, "reviewed version")
    sql = Path(__file__).resolve().parents[1] / "apps/api/src/ceii/estimation/sql"
    with connection() as db:
        compare(db, data)
        allocated = {
            (r["basin"], r["district"], r["road"]): r["allocated"]
            for r in query(db, data.dataset, "q03")
        }
        reports = [
            db.execute(text((sql / f"q{i:02}.sql").read_text()), vars(args)).all()
            for i in range(8, 13)
        ]
    totals, differences, factors, sensitivity, findings = reports
    require(list(map(len, reports)) == [1500, 120, 16, 56, 30], "report coverage")
    require(
        all(
            r.dataset == args.dataset and r.run == args.run
            for rows in reports
            for r in rows
        ),
        "isolation",
    )
    require(
        {r.code for r in findings if r.result == "UNRESOLVED"}
        == {"T13 Major", "T13 Total"},
        "Table 13",
    )
    with localcontext() as ctx:
        ctx.prec = 90
        silts = {r["road"]: r["silt_g_m2"] for r in data.roads}
        errors = []
        for r in factors:
            # Independent log-space evaluation and exact rational wet-day correction.
            log_power = (91 * silts[r.road].ln() + 102 * D("2.8").ln()) / 100
            reference = 2200 * log_power.exp() * 14251 / 14600
            errors.append(abs(r.equation / reference - 1))
        require(max(errors) < D("1e-47"), "equation factors")
        expected = {
            "published_factor": ("8063.580330", "1209.889787"),
            "engineering_equation": ("8063.441886", "1209.869014"),
        }
        for path, targets in expected.items():
            for pollutant, target in zip(("PM10", "PM2.5"), targets, strict=True):
                rows = [
                    r
                    for r in totals
                    if r.path == path
                    and r.pollutant == pollutant
                    and r.scenario == "baseline"
                ]
                cells = [r for r in rows if r.basin and r.road]
                require(
                    {(r.basin, r.district, r.road): r.annual_vmt_million for r in cells}
                    == allocated,
                    "Q03",
                )
                for r in cells:
                    (factor,) = [
                        x
                        for x in factors
                        if (x.basin, x.district, x.road)
                        == (r.basin, r.district, r.road)
                    ]
                    value = (
                        factor.published
                        if path == "published_factor"
                        else factor.equation
                    )
                    mass = value * r.annual_vmt_million / 2000
                    if pollutant == "PM2.5":
                        mass *= D(343) / 2286
                    require(
                        abs(mass - r.mass) < D("1e-44"), "cell conversion and profile"
                    )
                for group in rows:
                    direct = sum(
                        r.mass
                        for r in cells
                        if (
                            not group.basin
                            or (group.basin, group.district) == (r.basin, r.district)
                        )
                        and (not group.road or group.road == r.road)
                    )
                    require(direct == group.mass, "Q08 grouping")
                require(f"{sum(r.mass for r in cells):.6f}" == target, "county")
        for r in differences:
            require(
                r.signed == r.calculated - r.reference and abs(r.signed) == r.absolute,
                "Q09 residual",
            )
            require(
                abs(100 * r.signed / r.reference - r.relative_pct) < D("1e-12"),
                "Q09 percent",
            )
        for r in sensitivity:
            require(
                r.applicable and r.absolute == abs(r.mass - r.reference), "Q11 response"
            )
            if r.scenario.startswith("S07"):
                require(r.absolute < D("1e-44"), "regional conservation")
        print("Verified 64 baseline masses, 16 factors, Q03 and Q08-Q12", args.run)
        print("Maximum relative factor error", max(errors))


if __name__ == "__main__":
    main()
