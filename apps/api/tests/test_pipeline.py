"""Synthetic parser and pre-connection safety regression tests."""

import hashlib
import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from ceii import local_db
from ceii.inventory import __main__ as cli
from ceii.inventory import sources
from ceii.inventory.normalize import allocate, context, dimension, frame, normalize
from ceii.inventory.sources import CONTEXT, METHOD, PILOT, Finding, Row, digest, inspect

type Sample = tuple[dict[str, Row], dict[str, bytes]]


def test_reviewed_registry() -> None:
    entries = json.loads((sources.DATA / "manifest.json").read_bytes())
    assert len(entries) == 24
    assert {
        r["path"]: digest(r) for r in entries if r["path"] in sources.PINS
    } == sources.PINS


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "missing_required",
        "checksum",
        "wrong_size",
        "signature",
        "edition",
        "lineage",
        "duplicate_artifact",
        "invalid_path",
        "unsafe_path",
    ],
)
def test_inspect(
    tmp_path: Path, synthetic: Sample, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    records, raw = synthetic
    if case == "signature":
        raw[METHOD] = b"html"
        records[METHOD].update(bytes=4, sha256=hashlib.sha256(b"html").hexdigest())
    monkeypatch.setattr(sources, "PINS", {k: digest(r) for k, r in records.items()})
    for k, v in raw.items():
        path = tmp_path / k
        path.parent.mkdir(exist_ok=True)
        if k == PILOT:
            if case == "missing_required":
                continue
            if case == "unsafe_path":
                path.symlink_to(tmp_path / METHOD)
                continue
            if case == "checksum":
                v = v[:-1] + b"!"
            if case == "wrong_size":
                v += b"!"
        path.write_bytes(v)
    entries = [*records.values(), dict(records[METHOD], path="raw/optional.pdf")]
    if case == "duplicate_artifact":
        entries.append(records[METHOD])
    if case == "edition":
        records[METHOD]["version"] = "other"
    if case == "lineage":
        records[PILOT]["history"] = "other"
    if case == "invalid_path":
        entries[-1]["path"] = "../outside"
    (tmp_path / "manifest.json").write_text(json.dumps(entries))
    if case == "valid":
        _, verified, summary = inspect(tmp_path)
        assert sum(x["verified"] for x in summary) == 3
        (tmp_path / PILOT).write_bytes(b"changed")
        assert verified == raw
    else:
        with pytest.raises(Finding, match=case):
            inspect(tmp_path)


def test_normalized(synthetic: Sample) -> None:
    records, raw = synthetic
    data = normalize(records, raw)
    assert data.county["geoid"] == "06065"
    assert data.county["profile25"] == D("0.12") and data.county["profile10"] == D(
        "0.6"
    )
    assert data.regions[0]["pm10"] == D("9.99") and data.regions[0]["pm25"] == 0
    assert data.allocated == 123 and len(data.cells) == 16
    assert str(data.roads[0]["silt_g_m2"]) == "0.0123400"
    header, *rows = raw[PILOT].splitlines()
    raw[PILOT] = b"\n".join([header, *reversed(rows)])
    second = normalize(records, raw)
    assert [r["pm10"] for r in data.cells] == [r["pm10"] for r in second.cells]
    assert second.cells[0]["source_row"] != data.cells[0]["source_row"]


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("year,", "", "header"),
        ("year,", "year,new,", "header"),
        ("year,", "year,year,", "header"),
        ("2023,", "2023,extra,", "width"),
        ("2023,", "2022,", "scope"),
        ("06065", "6065", "scope"),
        ("US short tons/year", "kg", "scope"),
        ("7/10", "10/7", "page_order"),
        ("Freeway", "Other", "coverage"),
        ("0.25", "0.24", "inconsistent"),
        ("0.0123400", "0.1", "inconsistent"),
        (",2,1,0,", ",5,1,0,", "inconsistent"),
        (",2,1,0,", ",2,1,2,", "particle_order"),
        (",2,1,0,", ",2,2,0,", "outside_display_bound"),
        *[
            (",2,1,0,", f",2,{token},0,", code)
            for token, code in [
                ("", "missing"),
                ("S", "suppressed"),
                ("N/A", "not_applicable"),
                ("bad", "invalid_decimal"),
                ("NaN", "nonfinite"),
                ("+Infinity", "nonfinite"),
                ("-Infinity", "nonfinite"),
                ("-1", "range"),
            ]
        ],
    ],
)
def test_reject_csv(synthetic: Sample, old: str, new: str, code: str) -> None:
    records, raw = synthetic
    raw[PILOT] = raw[PILOT].replace(old.encode(), new.encode(), 1)
    with pytest.raises(Finding, match=code) as error:
        normalize(records, raw)
    assert set(error.value.issue) == {
        "severity",
        "artifact",
        "code",
        "location",
        "record",
        "field",
        "description",
    }


def test_keys_and_merge(synthetic: Sample) -> None:
    _, raw = synthetic
    df = frame(raw[PILOT])
    roads = dimension(df, ["road"], ["road_fraction"])
    regions = dimension(df, ["basin", "district"], ["region_fraction"])
    keys = df[["basin", "district", "road"]].copy()
    keys.iloc[0] = keys.iloc[1]
    with pytest.raises(Finding, match="cardinality"):
        allocate(roads, regions, keys, D(123))
    rows = raw[PILOT].splitlines()
    with pytest.raises(Finding, match="duplicate_key"):
        frame(b"\n".join([*rows[:-1], rows[1]]))
    with pytest.raises(Finding, match="count"):
        frame(b"\n".join(rows[:-1]))


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('{"million', '{"days":"3","million'),
        ('["0.12", "0.6"]', '["0.6","0.12"]'),
        ('["9.99", "0"]', '["0","9.99"]'),
        ('"365"', '"1"'),
        ('"123"', '"0"'),
        ('"123"', "123"),
        ('"5"', '"366"'),
        ('"k":', '"other":'),
    ],
)
def test_context(synthetic: Sample, old: str, new: str) -> None:
    with pytest.raises(Finding):
        context(synthetic[1][CONTEXT].replace(old.encode(), new.encode(), 1))


def test_invalid_input_precedes_database(
    monkeypatch: pytest.MonkeyPatch, synthetic: Sample
) -> None:
    synthetic[1][PILOT] = b"invalid"
    monkeypatch.setattr(cli, "inspect", lambda: (*synthetic, []))
    monkeypatch.setattr(
        cli, "ingest", lambda *_: pytest.fail("Unexpected database access")
    )
    assert cli.main(["load", "--local-test"]) == 1
    for args in [["load"], ["analyze", "--dataset", "x", "--report", "bad"]]:
        with pytest.raises(SystemExit, match="2"):
            cli.main(args)


@pytest.mark.parametrize(
    "override", ["PGOPTIONS", "DOCKER_HOST", "COMPOSE_FILE", "DOCKER_CONTEXT"]
)
def test_routing(monkeypatch: pytest.MonkeyPatch, override: str) -> None:
    monkeypatch.setenv(override, "untrusted")
    with pytest.raises(ValueError):
        local_db.guard(55432)


def test_version_inputs(synthetic: Sample) -> None:
    records, raw = synthetic
    initial = normalize(records, raw)
    assert (
        initial.dataset == normalize(dict(reversed(list(records.items()))), raw).dataset
    )
    assert initial.dataset != normalize(records, raw, "another-version").dataset
    records[METHOD]["version"] = "superseding edition"
    assert initial.dataset != normalize(records, raw).dataset


def test_reject_ownership(monkeypatch: pytest.MonkeyPatch) -> None:
    def docker(*args: str) -> str:
        if args[0] == "context":
            return "unix:///var/run/docker.sock"
        return "unrelated"

    monkeypatch.setattr(local_db, "docker", docker)
    with pytest.raises(ValueError, match="ownership"):
        local_db.guard(55432)
