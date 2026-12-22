"""Bounded single-parameter experiments. A path shares one baseline across families."""

from dataclasses import dataclass, replace
from decimal import Decimal as D

from .domain import ACTIVITY, EQUATION, PATHS, Estimate, Inputs, calculate, scientific


@dataclass(frozen=True)
class Scenario:
    scenario: str
    title: str
    parameter: str
    parameter_unit: str
    original: D
    modified: D
    interpretation: str

    @property
    def paths(self) -> tuple[str, ...]:
        return (
            PATHS
            if self.parameter
            in ("activity", "ratio", "Local share", "MD/MOJ share", "none")
            else (EQUATION,)
        )


BASELINE = Scenario(
    "baseline",
    "Printed inputs",
    "none",
    "identity",
    D(1),
    D(1),
    "Uncontrolled primary dust benchmark",
)


@scientific
def definitions(data: Inputs) -> tuple[Scenario, ...]:
    data.validate()
    local = next(x for x in data.roads if x.name == "Local")
    moj = next(x for x in data.regions if x.name == "MD/MOJ")
    cases = []
    for prefix, title, key, unit, value, note in [
        (
            "S01",
            "Annual travel",
            "activity",
            ACTIVITY,
            data.annual_vmt_million,
            "Linear activity response at fixed shares",
        ),
        (
            "S02",
            "Fleet weight",
            "weight",
            "US tons/vehicle",
            data.weight_us_tons,
            "Fixed fleet proxy, weight elasticity 1.02",
        ),
        (
            "S03_all",
            "All road silt",
            "silt scale",
            "multiplier",
            D(1),
            "All silt inputs scale together with elasticity 0.91",
        ),
        (
            "S03_local",
            "Local silt",
            "Local silt",
            "g/m²",
            local.silt_g_m2,
            "County effect depends on Local contribution",
        ),
        (
            "S04",
            "Wet days",
            "wet days",
            "days/year",
            data.wet_days,
            "Rain adjustment only, no weather forecast",
        ),
        (
            "S05",
            "Exploratory size ratio",
            "ratio",
            "fraction",
            data.ratio,
            "Exploratory change to PM2.5 only",
        ),
        (
            "S06",
            "Local versus Freeway",
            "Local share",
            "fraction",
            local.fraction,
            "One point offset by Freeway at fixed county travel",
        ),
        (
            "S07",
            "MD/MOJ versus MD/SC",
            "MD/MOJ share",
            "fraction",
            moj.fraction,
            "One point offset by MD/SC, county response depends on regional factors",
        ),
    ]:
        step = {"S04": D(10), "S06": D("0.01"), "S07": D("0.01")}.get(
            prefix, value * D("0.1")
        )
        for direction, change in (("minus", -step), ("plus", step)):
            cases.append(
                Scenario(
                    f"{prefix}_{direction}",
                    title + " " + direction,
                    key,
                    unit,
                    value,
                    value + change,
                    note,
                )
            )
        if prefix == "S02":
            cases.append(
                Scenario(
                    "S02_historical",
                    "Historical weight only",
                    key,
                    unit,
                    value,
                    D("2.4"),
                    "Fixed other inputs, no historical inventory reconstruction",
                )
            )
        if prefix == "S05":
            cases.append(
                Scenario(
                    "S05_rounded",
                    "Exploratory rounded ratio",
                    key,
                    unit,
                    value,
                    D("0.15"),
                    "Exploratory profile precision comparison",
                )
            )
    cases.append(
        Scenario(
            "S08_proxy",
            "Local scaling proxy",
            "Local silt",
            "g/m²",
            local.silt_g_m2,
            D("0.135") * D("6.2"),
            "Precision experiment only, original upstream value unknown",
        )
    )
    return tuple(cases)


@scientific
def execute(data: Inputs, path: str, case: Scenario) -> Estimate:
    if case not in definitions(data) or path not in case.paths:
        raise ValueError("Unknown, altered or inapplicable scenario for this path")
    value = case.modified
    delta = value - case.original
    match case.parameter:
        case "activity":
            updated = replace(data, annual_vmt_million=value)
        case "weight":
            updated = replace(data, weight_us_tons=value)
        case "wet days":
            updated = replace(data, wet_days=value)
        case "ratio":
            return calculate(data, path, ratio=value)
        case "silt scale":
            updated = replace(
                data,
                roads=tuple(
                    replace(r, silt_g_m2=r.silt_g_m2 * value) for r in data.roads
                ),
            )
        case "Local silt":
            updated = replace(
                data,
                roads=tuple(
                    replace(r, silt_g_m2=value) if r.name == "Local" else r
                    for r in data.roads
                ),
            )
        case "Local share":
            changes = {"Local": delta, "Freeway": -delta}
            updated = replace(
                data,
                roads=tuple(
                    replace(r, fraction=r.fraction + changes.get(r.name, D(0)))
                    for r in data.roads
                ),
            )
        case "MD/MOJ share":
            changes = {"MD/MOJ": delta, "MD/SC": -delta}
            updated = replace(
                data,
                regions=tuple(
                    replace(g, fraction=g.fraction + changes.get(g.name, D(0)))
                    for g in data.regions
                ),
            )
        case _:
            raise ValueError("Unsupported parameter")
    return calculate(updated, path)
