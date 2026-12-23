import os
import re
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url
from sqlalchemy.exc import ArgumentError


def database_url(raw: str) -> URL:
    try:
        url = make_url(raw)
        if url.drivername not in {
            "postgres",
            "postgresql",
            "postgresql+psycopg",
        } or not all((url.host, url.username, url.password, url.database)):
            raise ValueError
        return url.set(drivername="postgresql+psycopg")
    except (ArgumentError, ValueError, TypeError):
        raise ValueError("Invalid database configuration") from None


def test_target() -> URL:
    if os.getenv("PGHOSTADDR") or os.getenv("PGSERVICE"):
        raise ValueError("External libpq routing is forbidden for test targets")
    raw = dotenv_values(
        Path(__file__).resolve().parents[2] / ".env.test", interpolate=False
    ).get("CEII_TEST_URL")
    url = database_url(raw or "")
    if (
        url.host != "127.0.0.1"
        or url.database != "ceii_test"
        or url.username != "ceii_test"
        or not url.port
        or url.query
        or not re.fullmatch("[a-f0-9]{48}", url.password or "")
    ):
        raise ValueError("Expected the dedicated loopback test database")
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True, env_file=".env")
    ceii_demo: Literal["off", "inventory", "monitoring", "both"] = "off"
    ceii_demo_sha256: str = ""
    environment: Literal["development", "production"] = "development"
    origins: str = ""
    database_url: SecretStr | None = None

    @property
    def cors_origins(self) -> list[str]:
        if self.environment == "production" and self.origins == "same-origin":
            return []
        return self.origins.split(",")

    @model_validator(mode="after")
    def validate_settings(self) -> "Settings":
        prod = self.environment == "production"
        if not self.origins and not prod:
            self.origins = "http://127.0.0.1:5173,http://127.0.0.1:4173"
        for value in self.cors_origins:
            u = urlsplit(value)
            if (
                not u.hostname
                or not all(
                    re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
                    for part in u.hostname.split(".")
                )
                or value
                != f"{u.scheme}://{u.hostname}" + (f":{u.port}" if u.port else "")
                or (
                    prod
                    and (
                        u.scheme != "https"
                        or "." not in u.hostname
                        or u.hostname.endswith(".localhost")
                        or re.fullmatch(r"[\d.]+", u.hostname)
                    )
                )
                or (
                    not prod
                    and (
                        u.scheme != "http"
                        or u.hostname not in {"localhost", "127.0.0.1"}
                    )
                )
            ):
                raise ValueError("Invalid browser origin")
        if self.ceii_demo != "off":
            if (
                not prod
                or self.origins != "same-origin"
                or not self.database_url
                or not re.fullmatch("[a-f0-9]{64}", self.ceii_demo_sha256)
                or any(os.getenv(k) for k in ("PGSERVICE", "PGHOSTADDR", "PGOPTIONS"))
            ):
                raise ValueError("Expected pinned production demo configuration")
            url = database_url(self.database_url.get_secret_value())
            if (url.host, url.port, url.database, url.username) != (
                "db",
                5432,
                "ceii_prod",
                "ceii_api",
            ) or url.query:
                raise ValueError("Unexpected demo database configuration")
        if self.database_url:
            url = database_url(self.database_url.get_secret_value())
            if prod and (
                url.host in {"localhost", "127.0.0.1", "::1"}
                or url.query.get("sslmode") == "disable"
            ):
                raise ValueError("Unsafe production database")
        return self
