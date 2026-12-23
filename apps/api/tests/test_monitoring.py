"""Fictional sites only. No provider archives required."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from ceii.api.monitoring import Reported, Stations
from ceii.config import Settings
from ceii.config import test_target as target
from ceii.main import create_app
from ceii.monitor_archive import checked
from ceii.preview import monitor, preview

ROOT = "/api/v1/monitoring/"
PIN = "a" * 64


def fixture() -> dict[str, Any]:
    obs = {"state": "reported", "days": 7, "mean": "0.00", "peak": "0"}
    return {
        "version": PIN,
        "year": 2023,
        "geoid": "06065",
        "unit": "µg/m³",
        "registry": "b" * 64,
        "county_sha256": "c" * 64,
        "sites": tuple(
            {
                "aqs": f"0606599{i:02}",
                "name": f"Fictional {i}",
                "area": "Artificial",
                "record": "00000.html",
                "lat": f"33.{i}",
                "lon": "-116.1",
                "datum": "NAD83",
                "pm10": obs,
                "pm25": obs if i < 3 else {"state": "unreported"},
            }
            for i in range(6)
        ),
        "boundary": ((-117.0, 33.1), (-116.0, 33.1), (-116.0, 34.0), (-117.0, 33.1)),
    }


def test_separate_selection() -> None:
    air = Stations(**fixture())
    cfg = Settings(
        database_url=SecretStr(target().render_as_string(hide_password=False))
    )
    with TestClient(create_app(cfg, air=air), base_url="http://127.0.0.1") as c:
        assert c.get("/api/v1/inventory/status").json()["mode"] == "disabled"
        status = c.get(ROOT + "status")
        assert status.json() == {
            "version": PIN,
            "mode": "local_preview",
            "publication_authorized": False,
        }
        assert status.headers["cache-control"] == "no-store"
        headers = {"Monitoring-Version": PIN}
        url = ROOT + "stations"
        data = c.get(url, headers=headers)
        assert data.json() == air.model_dump(mode="json")
        assert len(data.content) < 32768 and data.headers["cache-control"] == "no-store"
        assert c.get(url, headers={"Monitoring-Version": "d" * 64}).status_code == 409
        for invalid in (
            {},
            {"Monitoring-Version": "malformed"},
            {"Host": "remote.test"},
            {"Origin": "https://other.example"},
            {"Inventory-Version": PIN},
        ):
            response = c.get(url, headers=invalid)
            assert response.status_code == 422 and response.json() == {
                "error": "invalid_request"
            }
        assert c.get(url, headers=[("Monitoring-Version", PIN)] * 2).status_code == 422
        assert c.get(url + "?site=0", headers=headers).status_code == 422
        assert c.get(ROOT + "status?pin=test").status_code == 422
        for origin, expected in [
            ("http://127.0.0.1:4173", 200),
            ("http://localhost:4173", 400),
        ]:
            response = c.options(
                url,
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Headers": "Monitoring-Version",
                },
            )
            assert response.status_code == expected
        assert (
            c.get(url, headers={**headers, "Origin": "https://remote.test"}).status_code
            == 422
        )
    with pytest.raises(ValueError):
        create_app(
            Settings(
                environment="production",
                database_url=None,
                origins="https://example.org",
            ),
            air=air,
        )


@pytest.mark.parametrize(
    "bad",
    [
        {"year": 2022},
        {"unit": "tons"},
        {"sites": ()},
        {"boundary": ()},
        {"registry": "unknown"},
        {"extra": "secret"},
    ],
)
def test_shape(bad: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Stations(**(fixture() | bad))


@pytest.mark.parametrize(
    "bad",
    [
        {"days": 0},
        {"days": 366},
        {"mean": "NaN"},
        {"mean": "-1"},
        {"mean": "2"},
        {"peak": "*"},
    ],
)
def test_reading(bad: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Reported.model_validate(
            {"state": "reported", "days": 1, "mean": "0", "peak": "1"} | bad
        )


def test_duplicate_and_axes() -> None:
    for bad in ({"aqs": "060659901"}, {"lat": "-116.5"}, {"datum": "unknown"}):
        values = fixture()
        values["sites"][0].update(bad)
        with pytest.raises(ValidationError):
            Stations(**values)


def test_tamper(tmp_path: Path) -> None:
    f = tmp_path / "sample"
    f.write_bytes(b"artificial")
    with pytest.raises(ValueError):
        checked(f, PIN)
    with pytest.raises(ValueError):
        checked(f, PIN, 100)
    with pytest.raises(ValueError):
        monitor("invalid")
    with pytest.raises(ValueError, match="verification failed"):
        monitor(PIN)
    with pytest.raises(ValueError):
        preview(None, None)
    with pytest.raises(ValueError):
        preview("x", None, PIN)
