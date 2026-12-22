"""Reviewed scalar benchmarks and artificial transformations. No provider files."""

from dataclasses import replace
from decimal import ROUND_DOWN, Inexact, localcontext
from decimal import Decimal as D
from itertools import product

import pytest

from ceii.estimation.__main__ import main
from ceii.estimation.domain import (
    EQUATION,
    LB_PER_TON,
    MASS,
    MILLION,
    PATHS,
    PUBLISHED,
    REGIONS,
    ROADS,
    Inputs,
    PublishedFactor,
    Region,
    Road,
    calculate,
    close,
    mass,
    precipitation,
    silt_term,
    weight_term,
)
from ceii.estimation.reconciliation import Reference, difference, reconcile, table13
from ceii.estimation.sensitivity import definitions, execute
from ceii.estimation.service import identity
from ceii.inventory.sources import Row


@pytest.fixture
def data() -> Inputs:
    shares = ["0.52", "0.28", "0.13", "0.07"]
    silt = ["0.015", "0.08", "0.08", "0.84"]
    factor = ["134.36", "616.36", "616.36", "5237.43"]
    return Inputs(
        D(23400),
        D("2.8"),
        D("34.9"),
        D(365),
        D("0.0022"),
        D("0.4572"),
        D("0.0686"),
        tuple(Road(r, D(shares[i]), D(silt[i])) for i, r in enumerate(ROADS)),
        tuple(
            Region(g, D(v))
            for g, v in zip(REGIONS, ["0.02", "0.02", "0.76", "0.20"], strict=True)
        ),
        tuple(
            PublishedFactor(g, r, D(factor[ROADS.index(r)]))
            for g, r in product(REGIONS, ROADS)
        ),
    )


def test_published_benchmark(data: Inputs) -> None:
    result = calculate(data, PUBLISHED)
    assert {r.name: r.pm10 for r in result.roads} == dict(
        zip(
            ROADS,
            map(D, ["817.446240", "2019.195360", "937.483560", "4289.455170"]),
            strict=True,
        )
    )
    assert [g.pm10 for g in result.regions] == list(
        map(D, ["161.2716066", "161.2716066", "6128.3210508", "1612.716066"])
    )
    assert result.county.pm10 == D("8063.580330")
    assert f"{result.county.pm25:.6f}" == "1209.889787"
    assert f"{result.ratio:.10f}" == "0.1500437445"
    assert f"{result.roads[2].pm10_pct:.10f}" == "53.1954168552"
    sample = next(
        c for c in result.cells if (c.region, c.road) == ("MD/MOJ", "Freeway")
    )
    assert (sample.annual_vmt_million, sample.pm10) == (D("243.36"), D("16.3489248"))
    assert sample.factor.precipitation_adjustment is None
    assert (
        calculate(
            replace(
                data,
                wet_days=D(365),
                weight_us_tons=D(1),
                roads=tuple(replace(r, silt_g_m2=D(0)) for r in data.roads),
            ),
            PUBLISHED,
        )
        == result
    )


def test_equation_benchmark(data: Inputs) -> None:
    result = calculate(data, EQUATION)
    assert [f"{c.factor.lb_per_million_vmt:.6f}" for c in result.cells[:4]] == [
        "616.351199",
        "134.356723",
        "5237.336851",
        "616.351199",
    ]
    assert f"{result.county.pm10:.6f}" == "8063.441886"
    assert f"{result.county.pm25:.6f}" == "1209.869014"
    assert precipitation(D(0), D(365)) == 1
    assert precipitation(D(365), D(365)) == D("0.75")
    assert weight_term(D(3)) > weight_term(D(2)) > 0
    assert silt_term(D(1)) > silt_term(D("0.2")) > silt_term(D(0)) == 0


def test_log_reference_and_context(data: Inputs) -> None:
    result = calculate(data, EQUATION)
    with localcontext() as ctx:
        ctx.prec = 90
        for c in result.cells:
            silt = next(r.silt_g_m2 for r in data.roads if r.name == c.road)
            dry = (
                D("0.0022") * (D("0.91") * silt.ln() + D("1.02") * D("2.8").ln()).exp()
            )
            assert c.factor.unadjusted_lb_per_vmt is not None
            assert abs(dry - c.factor.unadjusted_lb_per_vmt) < D("1e-49")
            expected = dry * (D(14251) / 14600) * 1000000
            assert abs(c.factor.lb_per_million_vmt / expected - 1) < D("1e-47")
        ctx.prec = 5
        ctx.rounding = ROUND_DOWN
        ctx.traps[Inexact] = True
        assert calculate(data, EQUATION) == result
        assert ctx.prec == 5 and ctx.rounding == ROUND_DOWN


def test_units() -> None:
    assert LB_PER_TON == 2000 and MILLION == 1000000
    assert mass(D(1), D(2000)) == 1
    assert mass(D("0.25"), D(4000)) == D("0.25") * 1000000 * D("0.004") / 2000
    for invalid in (
        D(-1),
        D("NaN"),
        D("Infinity"),
        D("-Infinity"),
        D("1e9999"),
        D("0e9999"),
        D("1e-9999"),
    ):
        with pytest.raises(ValueError):
            mass(D(1), invalid)
    with pytest.raises(ValueError):
        mass(0.1, D(1))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "field,value",
    [
        ("annual_vmt_million", "-1"),
        ("weight_us_tons", "0"),
        ("weight_us_tons", "1e35"),
        ("k_lb_per_vmt", "-1"),
        ("wet_days", "366"),
        ("wet_days", "-1"),
        ("averaging_days", "0"),
        ("profile10", "0"),
        ("profile10", "1.1"),
        ("profile25", "-1"),
        ("profile25", "0.5"),
        ("profile25", "NaN"),
    ],
)
def test_bounds(data: Inputs, field: str, value: str) -> None:
    with pytest.raises(ValueError):
        change: Row = {field: D(value)}
        calculate(replace(data, **change), EQUATION)


def test_invalid_dimensions(data: Inputs) -> None:
    for bad in (
        replace(data, factors=data.factors[:-1]),
        replace(data, factors=data.factors[1:] + (data.factors[1],)),
        replace(data, roads=data.roads[1:]),
        replace(data, regions=data.regions[1:] + (Region("SS/XX", D("0.02")),)),
        replace(data, regions=data.regions[1:] + (Region("MD/MOJ", D("0.05")),)),
        replace(data, roads=(replace(data.roads[0], silt_g_m2=D(-1)), *data.roads[1:])),
        replace(
            data, roads=(replace(data.roads[0], fraction=D("1.1")), *data.roads[1:])
        ),
        replace(data, mass_unit="metric tonnes/year"),
        replace(data, factor_unit="lb/VMT"),
        replace(data, activity_unit="VMT/day"),
    ):
        with pytest.raises(ValueError):
            calculate(bad, PUBLISHED)
    with pytest.raises(ValueError):
        calculate(data, "unknown")


@pytest.mark.parametrize("path", PATHS)
def test_order_scaling_and_zero(data: Inputs, path: str) -> None:
    base = calculate(data, path)
    reordered = replace(
        data,
        roads=data.roads[::-1],
        regions=data.regions[::-1],
        factors=data.factors[::-1],
    )
    assert base == calculate(reordered, path)
    assert identity(data, "test") == identity(reordered, "test")
    assert identity(data, "test") != identity(data, "test", "other")
    assert identity(data, "test") != identity(replace(data, wet_days=D(0)), "test")
    assert len(base.cells) == 16 and base.county.annual_vmt_million == 23400
    with localcontext() as ctx:
        ctx.prec = 60
        twice = calculate(replace(data, annual_vmt_million=D(46800)), path)
        assert close(twice.county.pm10, 2 * base.county.pm10)
        assert close(twice.county.pm25, 2 * base.county.pm25)
    zero = calculate(replace(data, annual_vmt_million=D(0)), path)
    assert all(c.pm10 == c.pm25 == 0 for c in zero.cells)
    assert all(c.pm10_pct is None and c.pm25_pct is None for c in zero.roads)
    assert calculate(replace(data, profile25=D(0)), path).county.pm25 == 0


def test_reference_independence(data: Inputs) -> None:
    base = (calculate(data, PUBLISHED), calculate(data, EQUATION))
    refs = tuple(
        Reference(g, r, D(1), D(0)) for g, r in product(REGIONS, (*ROADS, None))
    )
    changed = tuple(replace(x, pm10=D(2)) for x in refs)
    before = reconcile(base, refs)
    after = reconcile(base, changed)
    assert before != after
    assert [x.difference.value for x in before if x.basis in PATHS] == [
        x.difference.value for x in after if x.basis in PATHS
    ]
    assert base == (calculate(data, PUBLISHED), calculate(data, EQUATION))
    assert len(before) == 196
    with pytest.raises(ValueError):
        reconcile(base, refs[:-1])
    delta = difference(D(3), D(0), MASS)
    assert (
        delta.result == "ZERO_REFERENCE"
        and delta.relative_pct is None
        and delta.absolute == 3
    )
    delta = difference(D(1), D(4), MASS)
    assert (delta.signed, delta.absolute, delta.relative_pct) == (D(-3), D(3), D(-75))


def test_external_example() -> None:
    rows = table13(
        *(
            tuple(map(D, row.split()))
            for row in (
                "99.79 244.94 54.43 54.43",
                "127.42 253.91 253.91 2063.83",
                "6.36 31.01 6.91 56.17 100.45",
            )
        )
    )
    assert [x.comparison.value for x in rows] == list(
        map(
            D,
            ["6.35762090", "31.09635770", "6.91016065", "56.16713345", "100.53127270"],
        )
    )
    assert [r.overlap for r in rows] == [True, False, True, True, False]
    assert rows[1].low == D("31.0951105875") > rows[1].printed_high == D("31.015")
    assert rows[1].high == D("31.0976048375") and rows[1].printed_low == D("31.005")


@pytest.mark.parametrize("path", PATHS)
def test_all_experiments(data: Inputs, path: str) -> None:
    base = calculate(data, path)
    cases = definitions(data)
    assert len({s.scenario for s in cases}) == 19
    assert sum(path in s.paths for s in cases) == (9 if path == PUBLISHED else 19)
    with localcontext() as ctx:
        ctx.prec = 70
        for case in cases:
            family = case.scenario[:3]
            if path == PUBLISHED and family in ("S02", "S03", "S04", "S08"):
                with pytest.raises(ValueError, match="inapplicable"):
                    execute(data, path, case)
                continue
            result = execute(data, path, case)
            ratio = case.modified / case.original
            if case.scenario.endswith(("_plus", "_minus")):
                sign = 1 if case.scenario.endswith("plus") else -1
                if family in ("S06", "S07", "S04"):
                    assert case.modified - case.original == sign * (
                        10 if family == "S04" else D("0.01")
                    )
                else:
                    assert close(ratio, 1 + sign * D("0.1"))
            else:
                assert case.modified == D(
                    {"S02": "2.4", "S05": "0.15", "S08": "0.837"}[family]
                )
            for a, b in zip(base.cells, result.cells, strict=True):
                expected = D(1)
                if family == "S01":
                    expected = ratio
                elif family == "S02":
                    expected = ratio ** D("1.02")
                elif family in ("S03", "S08"):
                    if case.parameter == "silt scale" or a.road == "Local":
                        expected = ratio ** D("0.91")
                    else:
                        assert a == b
                elif family == "S04":
                    expected = (1460 - case.modified) / (1460 - case.original)
                elif family == "S06":
                    expected = {
                        "Local": ratio,
                        "Freeway": (D("0.59") - case.modified) / D("0.52"),
                    }.get(a.road, D(1))
                elif family == "S07":
                    expected = {"MD/MOJ": ratio, "MD/SC": 2 - ratio}.get(a.region, D(1))
                assert close(b.pm10, a.pm10 * expected)
                assert close(
                    b.pm25, a.pm25 * expected * (ratio if family == "S05" else 1)
                )
                if family in ("S01", "S05", "S06", "S07"):
                    assert a.factor == b.factor
            if family != "S01":
                assert result.county.annual_vmt_million == 23400
            if family == "S07":
                assert close(result.county.pm10, base.county.pm10) and close(
                    result.county.pm25, base.county.pm25
                )
            if family == "S06":
                assert (result.county.pm10 > base.county.pm10) == (ratio > 1)
    assert base == calculate(data, path) and cases == definitions(data)


def test_regional_factors_and_invalid_scenarios(data: Inputs) -> None:
    varied = replace(
        data,
        factors=(
            replace(data.factors[0], lb_per_million_vmt=D(999)),
            *data.factors[1:],
        ),
    )
    case = next(c for c in definitions(varied) if c.scenario == "S07_plus")
    assert (
        execute(varied, PUBLISHED, case).county.pm10
        > calculate(varied, PUBLISHED).county.pm10
    )
    with pytest.raises(ValueError):
        execute(data, PUBLISHED, replace(case, modified=D("0.5")))
    for bad, key in [
        (replace(data, wet_days=D(1)), "S04_minus"),
        (replace(data, profile25=data.profile10), "S05_plus"),
    ]:
        with pytest.raises(ValueError):
            execute(
                bad, EQUATION, next(c for c in definitions(bad) if c.scenario == key)
            )


def test_cli_guards() -> None:
    for args in (
        ["load", "--dataset", "a" * 64],
        ["calculate"],
        ["calculate", "--dataset", "a" * 64, "--path", "bad"],
    ):
        with pytest.raises(SystemExit, match="2"):
            main(args)
    assert main(["inspect", "--dataset", "wrong"]) == 1
    assert main(["verify", "--dataset", "a" * 64, "--run", "bad"]) == 1
