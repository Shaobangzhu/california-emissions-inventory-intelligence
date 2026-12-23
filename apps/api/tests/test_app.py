import asyncio
from pathlib import Path
from typing import Literal

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy.exc import OperationalError

from ceii import main
from ceii.config import Settings, database_url


def local(url: str = "") -> Settings:
    return Settings(environment="development", origins="", database_url=SecretStr(url))


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_render_url(scheme: str) -> None:
    url = database_url(
        f"{scheme}://user:p%40ss%2F%25%3A@host:5432/inventory?sslmode=require&application_name=unit%20test"
    )
    assert (url.drivername, url.password, url.port) == (
        "postgresql+psycopg",
        "p@ss/%:",
        5432,
    )
    assert dict(url.query) == {"sslmode": "require", "application_name": "unit test"}


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "*",
        "same-origin,https://study.example.org",
        "http://example.org",
        "https://good.com/path",
        "https://user@site.com",
        "https://localhost",
        "https://bad..com",
        "https://127.0.0.1",
    ],
)
def test_production(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", origins=origin, database_url=None)


def test_same_origin_production() -> None:
    cfg = Settings(environment="production", origins="same-origin", database_url=None)
    with TestClient(main.create_app(cfg)) as client:
        assert client.get("/health").json() == {"status": "live"}
        headers = {"Origin": "https://study.example.org"}
        response = client.get("/api/v1/monitoring/status", headers=headers)
        assert "access-control-allow-origin" not in response.headers
        headers["Access-Control-Request-Method"] = "GET"
        assert client.options("/ready", headers=headers).status_code == 405
    with pytest.raises(ValidationError):
        Settings(environment="development", origins="same-origin", database_url=None)


def test_bad_database() -> None:
    with pytest.raises(ValidationError) as error:
        local("sqlite:///sensitive")
    assert "sensitive" not in str(error.value)


@pytest.mark.parametrize("url", ["", "postgresql://a:synthetic@127.0.0.1:1/ceii_test"])
def test_unavailable(url: str) -> None:
    with TestClient(main.create_app(local(url))) as client:
        r = client.get("/ready")
        assert (r.status_code, r.json()) == (503, {"status": "unavailable"})
        assert client.get("/health").json() == {"status": "live"}


@pytest.mark.parametrize("mode", ["timeout", "exception", "success"])
def test_probe(
    mode: Literal["timeout", "exception", "success"],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    called = 0

    async def fake() -> bool:
        nonlocal called
        called += 1
        if mode == "timeout":
            await asyncio.sleep(1)
        if mode == "exception":
            raise OperationalError(
                "synthetic-secret", {}, ValueError("synthetic-secret")
            )
        return True

    app = main.create_app(local())
    app.dependency_overrides[main.get_probe] = lambda: fake
    monkeypatch.setattr(main, "DEADLINE", 0.02)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert called == 0
        r = client.get("/ready")
        assert called == 1
        assert r.status_code == (200 if mode == "success" else 503)
        assert r.json() == {"status": "ready" if mode == "success" else "unavailable"}
        assert "synthetic-secret" not in caplog.text + r.text


@pytest.mark.parametrize(
    "origin", ["http://127.0.0.1:5173", "http://127.0.0.1:4173", "https://evil.example"]
)
def test_cors(origin: str) -> None:
    with TestClient(main.create_app(local())) as client:
        r = client.get("/health", headers={"Origin": origin})
        assert r.headers.get("access-control-allow-origin") == (
            origin if "127.0.0.1" in origin else None
        )


def test_postgres() -> None:
    if not Path(".env.test").exists():
        pytest.fail(
            "Generate isolated credentials and start Compose before integration"
        )
    with TestClient(main.test_app()) as client:
        r = client.get("/ready")
        assert (r.status_code, r.json()) == (200, {"status": "ready"})


def test_production_cors_and_no_database() -> None:
    app = main.create_app(
        Settings(
            environment="production",
            origins="https://study.example.org",
            database_url=None,
        )
    )
    with TestClient(app) as client:
        for origin, allowed in (
            ("https://study.example.org", True),
            ("http://127.0.0.1:5173", False),
        ):
            response = client.options(
                "/ready",
                headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
            )
            assert response.status_code == (200 if allowed else 400)
        assert client.get("/ready").status_code == 503
        assert client.get("/health").status_code == 200


@pytest.mark.parametrize(
    "raw",
    ["postgresql://a:b@localhost/test", "postgresql://a:b@host/test?sslmode=disable"],
)
@pytest.mark.parametrize("origins", ["https://study.example.org", "same-origin"])
def test_prod_unsafe(raw: str, origins: str) -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            origins=origins,
            database_url=SecretStr(raw),
        )


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://ceii_test:fake@outside:5432/ceii_test",
        "postgresql://ceii_test:"
        + ("a" * 48)
        + "@127.0.0.1:55432/ceii_test?host=outside",
    ],
)
def test_migration_guard(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    from ceii import config

    monkeypatch.setattr(
        config, "dotenv_values", lambda *args, **kwargs: {"CEII_TEST_URL": url}
    )
    with pytest.raises(ValueError):
        config.test_target()


def test_reject_inherited_routing(monkeypatch: pytest.MonkeyPatch) -> None:
    from ceii import config

    monkeypatch.setenv("PGHOSTADDR", "192.0.2.1")
    with pytest.raises(ValueError):
        config.test_target()
