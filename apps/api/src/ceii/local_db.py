"""Fail closed before migrations or offline inventory access."""

import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Connection, create_engine, text
from sqlalchemy.pool import NullPool

from .config import test_target
from .inventory.schema import HEAD, PREVIOUS

ROOT = Path(__file__).resolve().parents[4]


def docker(*args: str) -> str:
    try:
        return subprocess.run(
            ["docker", *args],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        raise ValueError("Cannot verify local Compose service") from None


def guard(port: int | None) -> None:
    if (
        any(
            os.getenv(k)
            for k in ("DOCKER_HOST", "DOCKER_CONTEXT", "COMPOSE_FILE", "PGOPTIONS")
        )
        or docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
        != "unix:///var/run/docker.sock"
    ):
        raise ValueError("Expected default local Docker socket and routing")
    project = os.environ.get("COMPOSE_PROJECT_NAME", "ceii01")
    container = docker("compose", "ps", "-q", "db")
    labels = '{{index .Config.Labels "com.docker.compose.project.working_dir"}}|{{index .Config.Labels "com.docker.compose.project"}}|{{index .Config.Labels "com.docker.compose.service"}}|{{.Config.Image}}|{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql"}}{{.Name}}{{end}}{{end}}'
    if (
        not container
        or docker("inspect", "--format", labels, container)
        != f"{ROOT}|{project}|db|postgres:18-bookworm|{project}_pgdata"
        or docker("compose", "port", "db", "5432") != f"127.0.0.1:{port}"
    ):
        raise ValueError("Compose ownership or port mismatch")


@contextmanager
def connection(*, migration: bool = False, write: bool = False) -> Iterator[Connection]:
    url = test_target()
    guard(url.port)
    engine = create_engine(
        url,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 3,
            "options": "-c statement_timeout=10000 -c lock_timeout=4000 -c search_path=public",
        },
    )
    try:
        with engine.begin() as db:
            if not (migration or write):
                db.execute(
                    text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                )
            identity = db.execute(
                text(
                    "SELECT current_database(), current_user, inet_server_port(), current_setting('server_version_num')::int / 10000, current_schema()"
                )
            ).one()
            if tuple(identity) != ("ceii_test", "ceii_test", 5432, 18, "public"):
                raise ValueError("Unexpected test database identity")
            versions = (
                list(db.scalars(text("SELECT version_num FROM public.alembic_version")))
                if db.scalar(text("SELECT to_regclass('public.alembic_version')"))
                else []
            )
            allowed = versions == [HEAD]
            if migration and versions == [PREVIOUS]:
                allowed = True
            if migration and not versions:
                allowed = not db.scalar(
                    text(
                        "SELECT EXISTS (SELECT FROM pg_class WHERE relnamespace='public'::regnamespace "
                        "AND relkind IN ('r','p','v','m','f','S') AND relname <> 'alembic_version')"
                    )
                )
            if not allowed:
                raise ValueError("Expected the reviewed Alembic head")
            yield db
    finally:
        engine.dispose()
