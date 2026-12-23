"""Source-free checks for the private Compose boundary."""

import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from ceii import demo
from ceii.api.selection import DEMO_IDENTITY, SCOPES
from ceii.config import Settings
from ceii.demo_transfer import verify
from ceii.local_db import connection
from ceii.main import create_app
from ceii.monitor_archive import VERSION

PIN = "a" * 64


def settings(role: str = "ceii_api", database: str = "ceii_prod") -> Settings:
    return Settings(
        environment="production",
        origins="same-origin",
        database_url=SecretStr(f"postgresql://{role}:fiction@db:5432/{database}"),
        ceii_demo="both",
        ceii_demo_sha256=PIN,
    )


def test_identity() -> None:
    for role, database in (("ceii_owner", "ceii_prod"), ("ceii_api", "ceii_test")):
        with pytest.raises(ValueError):
            settings(role, database)
    with connection() as db:
        assert db.scalar(text("SHOW transaction_read_only")) == "on"
        assert db.scalar(text("SELECT " + DEMO_IDENTITY)) is False


def test_missing_manifest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(demo, "MOUNT", tmp_path)
    with TestClient(create_app(settings()), base_url="http://localhost") as client:
        assert client.get("/health").status_code == 200
        for kind in ("inventory", "monitoring"):
            response = client.get(f"/api/v1/{kind}/status")
            assert response.status_code == 503
            assert response.json() == {"error": f"{kind}_unavailable"}
            assert response.headers["cache-control"] == "no-store"


def test_pinned_manifest(tmp_path: Path) -> None:
    m = demo.Manifest(
        dataset=PIN,
        run=PIN,
        fingerprint=PIN,
        schema_sha256=PIN,
        counts=dict.fromkeys(SCOPES, 1),
        files={
            "monitoring.json": VERSION,
            **{f"inventory/{name}.csv": PIN for name in SCOPES},
        },
    )
    file = tmp_path / "manifest.json"
    file.write_text(m.model_dump_json())
    pin = hashlib.sha256(file.read_bytes()).hexdigest()
    assert demo.manifest(tmp_path, pin) == m
    for key in ("dataset", "run", "fingerprint", "monitoring"):
        file.write_text(m.model_copy(update={key: "b" * 64}).model_dump_json())
        with pytest.raises(ValueError, match="Edition mismatch"):
            demo.manifest(tmp_path, pin)
    for change in (
        {"revision": "next"},
        {"monitoring": PIN},
        {"counts": {"extra": 1}},
        {"publication_authorized": True},
        {"files": {**m.files, "extra": PIN}},
    ):
        file.write_text(m.model_copy(update=change).model_dump_json())
        with pytest.raises(ValueError):
            demo.manifest(tmp_path, hashlib.sha256(file.read_bytes()).hexdigest())
    file.write_text(m.model_dump_json())
    (tmp_path / "inventory").mkdir()
    for path in m.files:
        (tmp_path / path).write_bytes(b"invalid")
    with pytest.raises(ValueError, match="Edition mismatch"):
        verify(tmp_path, pin)
