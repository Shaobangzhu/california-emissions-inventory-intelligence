"""Offline preparation and explicit, single-transaction Compose owner operations."""

import argparse
import csv
import hashlib
import io
import os
import sys
from pathlib import Path
from typing import cast

import psycopg
from sqlalchemy import URL, Connection, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from .api.selection import OWNER_FINGERPRINT, SCOPES, Selection
from .demo import MOUNT, Manifest, manifest, stations
from .estimation.schema import run as run_table
from .inventory.schema import HEAD
from .monitor_archive import DATA, VERSION, checked

# Only columns declared in the reviewed SQLAlchemy schema, in dependency order.
metadata = run_table.metadata
TABLES = {t.name: t for t in metadata.sorted_tables if t.name in SCOPES}
LOCAL = DATA / "demo"


class DemoError(ValueError):
    """Safe operator message with no row or connection details."""


def schema_hash(db: Connection) -> str:
    # Compare column types, nullability, defaults, keys, checks and indexes
    # with the migrated source. Constraint names may be generated differently.
    rows = db.execute(
        text("""
        SELECT table_name, column_name, data_type, is_nullable, column_default
        FROM information_schema.columns WHERE table_schema='public' AND table_name <> 'alembic_version'
        UNION ALL
        SELECT conrelid::regclass::text, contype::text, pg_get_constraintdef(oid), convalidated::text, NULL
        FROM pg_constraint WHERE connamespace='public'::regnamespace AND conrelid <> 0
          AND conrelid::regclass::text <> 'alembic_version'
        UNION ALL
        SELECT tablename, indexname, indexdef, NULL, NULL FROM pg_indexes
        WHERE schemaname='public' AND tablename <> 'alembic_version'
    """)
    )
    return hashlib.sha256("\n".join(sorted(map(str, rows))).encode()).hexdigest()


def driver(db: Connection) -> psycopg.Connection[tuple[object, ...]]:
    return cast(psycopg.Connection[tuple[object, ...]], db.connection.driver_connection)


def columns(name: str) -> str:
    return ", ".join(f'"{col.name}"' for col in TABLES[name].columns)


def extract(db: Connection, name: str, selection: Selection) -> tuple[bytes, int]:
    scope = SCOPES[name].replace(":dataset", "%(dataset)s").replace(":run", "%(run)s")
    keys = ", ".join(f'"{col.name}" COLLATE "C"' for col in TABLES[name].primary_key)
    query = f"SELECT {columns(name)} FROM public.{name} WHERE {scope} ORDER BY {keys}"
    with driver(db).cursor() as cursor:
        with cursor.copy(
            f"COPY ({query}) TO STDOUT (FORMAT CSV, HEADER)", selection.params
        ) as stream:
            data = b"".join(stream)
        return data, cursor.rowcount


def verify(root: Path, pin: str) -> tuple[Manifest, dict[str, bytes]]:
    m = manifest(root, pin)
    if {str(p.relative_to(root)) for p in root.rglob("*")} != {
        "manifest.json",
        "inventory",
        *m.files,
    }:
        raise DemoError("Unexpected or missing package files")
    stations(root, m)
    files = {}
    for name, table in TABLES.items():
        path = f"inventory/{name}.csv"
        files[name] = checked(root / path, m.files[path])
        reader = csv.reader(io.StringIO(files[name].decode(), newline=""), strict=True)
        header = next(reader, [])
        if header != list(table.columns.keys()):
            raise DemoError(f"Incorrect columns in {name}")
        count = 0
        for row in reader:
            count += 1
            if len(row) != len(header) or any(
                key in header and row[header.index(key)] != value
                for key, value in m.selection.params.items()
            ):
                raise DemoError(f"Invalid record or selection in {name}")
        if count != m.counts[name]:
            raise DemoError(f"Incorrect row count in {name}")
    return m, files


def prepare(dataset: str, run: str) -> str:
    from .attest import attest_snapshot
    from .estimation.service import archive
    from .local_db import connection
    from .monitor_archive import verify as verify_air

    source = archive(dataset)
    files = {"monitoring.json": verify_air(VERSION)}
    counts = {}
    with connection() as db:
        db.execute(text("SET LOCAL TIME ZONE 'UTC'"))
        selection = Selection(dataset, run, attest_snapshot(db, source, run))
        for name in TABLES:
            files[f"inventory/{name}.csv"], counts[name] = extract(db, name, selection)
        m = Manifest(
            dataset=dataset,
            run=run,
            fingerprint=selection.fingerprint,
            schema_sha256=schema_hash(db),
            counts=counts,
            files={k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
        )
    raw = (m.model_dump_json(indent=2) + "\n").encode()
    pin = hashlib.sha256(raw).hexdigest()
    if not LOCAL.exists():
        LOCAL.mkdir(mode=0o700)
        (LOCAL / "inventory").mkdir(mode=0o700)
        for path, data in {**files, "manifest.json": raw}.items():
            file = LOCAL / path
            with file.open("xb") as out:
                out.write(data)
            # Only the two individual read-only mounts need container UID access.
            file.chmod(0o600 if "/" in path else 0o644)
    verify(LOCAL, pin)
    return pin


def provision(db: Connection, m: Manifest) -> None:
    if db.scalar(
        text(
            "SELECT EXISTS (SELECT FROM pg_class WHERE relnamespace='public'::regnamespace)"
        )
    ):
        raise DemoError("Provisioning requires an empty public schema")
    metadata.create_all(db, tables=list(TABLES.values()), checkfirst=False)
    if schema_hash(db) != m.schema_sha256:
        raise DemoError("Schema differs from migrated source")
    db.execute(
        text("CREATE TABLE alembic_version (version_num varchar(32) PRIMARY KEY)")
    )
    db.execute(
        text("INSERT INTO alembic_version VALUES (:revision)"), {"revision": HEAD}
    )
    db.execute(text("GRANT USAGE ON SCHEMA public TO ceii_api"))
    db.execute(
        text(f"GRANT SELECT ON {', '.join(TABLES)}, alembic_version TO ceii_api")
    )
    db.execute(
        text(
            "ALTER ROLE ceii_api IN DATABASE ceii_prod SET default_transaction_read_only = on"
        )
    )


def load(db: Connection, m: Manifest, files: dict[str, bytes]) -> str:
    db.execute(
        text(
            f"LOCK TABLE {', '.join(TABLES)}, alembic_version IN SHARE ROW EXCLUSIVE MODE"
        )
    )
    if schema_hash(db) != m.schema_sha256 or list(
        db.scalars(text("SELECT version_num FROM alembic_version"))
    ) != [HEAD]:
        raise DemoError("Incorrect target schema or revision")

    def counts() -> dict[str, int]:
        return {
            name: db.execute(text(f"SELECT count(*) FROM public.{name}")).scalar_one()
            for name in TABLES
        }

    replay = any(counts().values())
    if not replay:
        with driver(db).cursor() as cursor:
            for name in TABLES:
                with cursor.copy(
                    f"COPY public.{name} ({columns(name)}) FROM STDIN (FORMAT CSV, HEADER MATCH)"
                ) as stream:
                    stream.write(files[name])
    if (
        counts() != m.counts
        or db.scalar(OWNER_FINGERPRINT, m.selection.params) != m.fingerprint
    ):
        raise DemoError("Conflicting or incomplete demo inventory")
    for name in TABLES:
        if extract(db, name, m.selection) != (files[name], m.counts[name]):
            raise DemoError(f"Conflicting package records in {name}")
    return "identical replay" if replay else "imported"


def owner(action: str) -> str:
    m, files = verify(MOUNT, os.environ["CEII_DEMO_SHA256"])
    url = URL.create(
        "postgresql+psycopg",
        username="ceii_owner",
        password=os.environ["CEII_OWNER_PASSWORD"],
        host="db",
        port=5432,
        database="ceii_prod",
    )
    engine = create_engine(
        url,
        hide_parameters=True,
        connect_args={
            "hostaddr": os.environ["CEII_DB_ADDRESS"],
            "connect_timeout": 3,
            "options": "-c statement_timeout=10000 -c lock_timeout=4000 -c search_path=public -c timezone=UTC",
        },
    )
    with engine.begin() as db:
        if not db.scalar(
            text("""
            SELECT current_database()='ceii_prod' AND current_user='ceii_owner' AND session_user=current_user
            AND pg_get_userbyid(datdba)=current_user AND current_schema()='public'
            AND inet_server_port()=5432 AND current_setting('server_version_num')::int/10000=18
            AND NOT EXISTS (SELECT FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname NOT IN ('information_schema','public'))
            AND NOT EXISTS (SELECT FROM pg_proc WHERE pronamespace='public'::regnamespace)
            FROM pg_database WHERE datname=current_database()
        """)
        ):
            raise DemoError("Unexpected demo target")
        if action == "provision":
            provision(db, m)
            return "provisioned " + HEAD
        return load(db, m, files)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    offline = commands.add_parser("prepare")
    offline.add_argument("dataset")
    offline.add_argument("run")
    commands.add_parser("verify").add_argument("pin")
    commands.add_parser("provision")
    commands.add_parser("import")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            print(prepare(args.dataset, args.run))
        elif args.action == "verify":
            print(verify(LOCAL, args.pin)[0].model_dump_json(indent=2))
        else:
            print(owner(args.action))
    except DemoError as exc:
        sys.exit(f"Demo {args.action} rejected. {exc}")
    except (
        csv.Error,
        SQLAlchemyError,
        psycopg.Error,
        OSError,
        KeyError,
        ValueError,
        TypeError,
    ) as exc:
        # Never echo database exception details, row contents or connection options.
        sys.exit(
            f"Demo {args.action} rejected ({type(exc).__name__}). Check package, identity and target state."
        )


if __name__ == "__main__":
    main()
