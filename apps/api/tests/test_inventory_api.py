"""Artificial candidates with an all-zero fine fraction and zero Freeway factor."""

import csv
import io
from dataclasses import replace
from decimal import Decimal as D
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from ceii.api import analytics
from ceii.api.exports import safe
from ceii.api.selection import FINGERPRINT, Selection
from ceii.config import Settings
from ceii.config import test_target as target
from ceii.contract import EXPECTED, contract
from ceii.estimation import storage
from ceii.estimation.reconciliation import table13
from ceii.estimation.service import Source
from ceii.local_db import connection
from ceii.main import create_app

PREFIX = "/api/v1/inventory/"
EXPORT = "/api/v1/exports/inventory."


def client(app: FastAPI) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1")


def test_empty_selection() -> None:
    with connection() as db:
        assert db.scalar(FINGERPRINT, {"dataset": "0" * 64, "run": "0" * 64}) is None
    with client(
        create_app(settings(), selection=Selection("0" * 64, "0" * 64, "0" * 64))
    ) as c:
        assert c.get(PREFIX + "summary").json() == {"error": "inventory_unavailable"}


def settings() -> Settings:
    return Settings(
        database_url=SecretStr(target().render_as_string(hide_password=False))
    )


@pytest.fixture
def pins(sources: list[Source]) -> list[Selection]:
    external = table13((D(1),) * 4, (D(1),) * 4, (D(1),) * 5)
    pins = []
    for src in sources:
        verified = storage.persist(replace(src, external=external))
        dataset, run = src.candidate.dataset, verified["run"]
        with connection() as db:
            digest = db.scalar(FINGERPRINT, {"dataset": dataset, "run": run})
            assert digest
        pins.append(Selection(dataset, run, digest))
    return pins


def test_surface() -> None:
    assert contract()
    with client(create_app(Settings(database_url=None))) as c:
        assert c.get(PREFIX + "status").json() == {
            "mode": "disabled",
            "publication_authorized": False,
        }
        for url in EXPECTED:
            if url.startswith("/api/") and not url.endswith("/status"):
                r = c.get(url)
                assert r.status_code == 503 and r.json() == {
                    "error": "monitoring_disabled"
                    if "/monitoring/" in url
                    else "inventory_disabled"
                }
            assert c.post(url).status_code == 405
        for url in ["/docs", "/openapi.json", "/api/v1/mobile/summary"]:
            assert c.get(url).status_code == 404
        assert c.get(PREFIX + "status?dataset=anything").status_code == 422
    prod = Settings(
        environment="production", origins="https://example.org", database_url=None
    )
    with pytest.raises(ValueError):
        create_app(prod, selection=Selection("x", "y", "z"))


@pytest.mark.parametrize("value", ["=1", "+cmd", "-2", "@name", " \t=1", "\n@abc"])
def test_protect(value: str) -> None:
    assert safe(value) == "'" + value
    assert safe(D("-1.234567890123456789")) == "-1.234567890123456789"
    assert safe("06065") == "06065" and safe(None) == ""


def test_routes(pins: list[Selection]) -> None:
    pin, other = pins
    with client(create_app(settings(), selection=pin)) as c:
        assert (
            c.get(PREFIX + "status", headers={"Host": "external.example"}).status_code
            == 422
        )
        assert (
            c.get(
                PREFIX + "summary", headers={"Inventory-Version": "invalid"}
            ).status_code
            == 422
        )
        for url in sorted(EXPECTED):
            r = c.get(url)
            if "/monitoring/" in url:
                assert r.status_code == (200 if url.endswith("status") else 503)
                assert pin.run not in r.text
                continue
            assert r.status_code == 200, url
            assert r.content == c.get(url).content
            if not url.startswith("/api/"):
                continue
            assert pin.run in r.text and other.dataset not in r.text
            assert "raw/" not in r.text and "postgresql" not in r.text
            assert r.headers["cache-control"] == "no-store"
            if not url.endswith("csv"):
                assert r.headers["content-type"] == "application/json"
            if "/inventory/" in url:
                assert r.json()["version"] == pin.version
                assert r.json()["publication_authorized"] is False
            assert (
                c.get(url, headers={"Inventory-Version": other.version}).status_code
                == 409
            )
            assert c.get(url + "?typo=x").status_code == 422
        for url in [
            "summary?pollutant=NOx",
            "summary?pollutant=PM10&pollutant=PM10",
            "summary?path=fake",
            "cells?road=Other",
            "cells?scenario=S01_bad",
            "regions?basin=SC&district=MOJ",
            "sensitivity?scenario=S02_plus&path=published_factor",
            "sensitivity?scenario=baseline",
            "comparisons?grain=road&basis=printed%20totals",
            "comparisons?road=Major",
            "comparisons?path=published_factor&basis=published_factor",
            "factors?district=secret",
        ]:
            res = c.get(PREFIX + url)
            assert res.status_code == 422 and res.json() == {
                "error": "invalid_request"
            }, url
        origin = "http://127.0.0.1:5173"
        assert (
            c.options(
                PREFIX + "status",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Headers": "Inventory-Version",
                },
            ).status_code
            == 200
        )
        assert (
            "access-control-allow-origin"
            not in c.get(
                PREFIX + "metadata", headers={"Origin": "https://bad.example"}
            ).headers
        )


def test_margins(pins: list[Selection]) -> None:
    with client(create_app(settings(), selection=pins[0])) as c:

        def rows(url: str) -> list[dict[str, Any]]:
            return list(c.get(PREFIX + url).json()["rows"])

        summary = rows("summary")
        assert len(summary) == 8
        assert {D(x["annual_vmt_million"]) for x in summary} == {123}
        assert all(isinstance(x["mass"], str) for x in summary)
        assert {
            D(x["mass"]) for x in summary if not x["path"] and x["pollutant"] == "PM10"
        } == {D("39.96"), D(40)}
        roads = rows("roads?road=Local&pollutant=PM10")
        ref = next(r for r in roads if not r["path"])
        assert D(ref["mass"]) == 16 and D(ref["contribution_pct"]) == 40
        assert D(ref["difference_points"]) == 0 and ref["ranking"] == 1
        assert len(rows("regions?basin=MD&path=engineering_equation")) == 4
        assert len(rows("cells?scenario=S02_plus&district=SC")) == 24
        assert len(rows("sensitivity")) == 56
        for item in (
            rows("sensitivity?pollutant=PM2.5")
            + rows("comparisons?pollutant=PM2.5")
            + rows("factors?road=Freeway")
        ):
            assert item["relative_pct"] is None and item["zero_reference"]
            assert item["result"] == "ZERO_REFERENCE"
        agency = [
            r
            for r in rows("comparisons?basis=printed%20totals&pollutant=PM10")
            if r["path"] is None
        ]
        assert len(agency) == 1 and agency[0]["value_basis"] == "published cells"
        assert D(agency[0]["signed"]) == D("0.04")
        assert agency[0]["result"] == "CONSISTENT_WITH_ROUNDING"
        assert len(rows("quality")) == 30
        assert len(rows("sources")) == 3
        suffix = "?road=Local&pollutant=PM10"
        csv_result = c.get(EXPORT + "csv" + suffix)
        assert csv_result.headers["content-type"] == "text/csv; charset=utf-8"
        assert "ceii-roads.csv" in csv_result.headers["content-disposition"]
        records = list(csv.DictReader(io.StringIO(csv_result.text)))
        assert len(records) == 2
        for row, wire in zip(
            records, c.get(EXPORT + "json" + suffix).json(), strict=True
        ):
            assert row["geoid"] == "06065"
            assert row["signed"] == wire["signed"] and row["path"] == wire["path"]


def test_isolation(pins: list[Selection]) -> None:
    pin, other = pins
    for selection in (
        replace(pin, dataset="0" * 64),
        replace(pin, run="0" * 64),
        replace(pin, dataset=other.dataset),
        replace(pin, fingerprint=other.fingerprint),
    ):
        with client(create_app(settings(), selection=selection)) as c:
            assert c.get("/ready").status_code == 200
            assert c.get(PREFIX + "status").json() == {"error": "inventory_unavailable"}
            assert c.get(EXPORT + "csv").status_code == 503
    with client(create_app(settings(), selection=pin)) as c:
        with connection(write=True) as db:
            db.execute(
                text(
                    "DELETE FROM calculated_cell WHERE run=:run AND scenario='S01_plus'"
                ),
                pin.params,
            )
        assert c.get(PREFIX + "summary").status_code == 503
    with client(create_app(settings(), selection=other)) as c:
        assert c.get(PREFIX + "summary").json()["run"] == other.run
        with connection(write=True) as db:
            db.execute(
                text(
                    "UPDATE calculation_finding SET detail='changed' WHERE run=:run AND code='units'"
                ),
                other.params,
            )
        assert c.get(PREFIX + "quality").json() == {"error": "inventory_unavailable"}


def test_failures(pins: list[Selection], monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app(settings(), selection=pins[0])
    with client(app) as c:
        url = PREFIX + "summary"

        def unavailable() -> None:
            r = c.get(url)
            assert r.status_code == 503 and r.json() == {
                "error": "database_unavailable"
            }

        original = app.state.engine
        app.state.engine = create_async_engine(target().set(port=1))
        unavailable()
        app.state.engine = original
        assert c.get(url).status_code == 200
        for sql in ("SELECT pg_sleep(3)", "DELETE FROM calculated_cell WHERE false"):
            with monkeypatch.context() as change:
                change.setitem(analytics.SQL, 13, sql)
                unavailable()
            assert c.get(url).status_code == 200
