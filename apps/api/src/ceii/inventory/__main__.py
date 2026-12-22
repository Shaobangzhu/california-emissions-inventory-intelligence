"""Offline local inventory commands. No provider requests or publication."""

import argparse
import json
import sys
from collections.abc import Sequence

from sqlalchemy.exc import SQLAlchemyError

from ceii.local_db import connection

from .analytics import SQL, analyze
from .normalize import normalize
from .sources import Finding, Row, inspect
from .storage import ingest, verify


def run(args: argparse.Namespace) -> Row:
    if args.command == "analyze":
        with connection() as db:
            return analyze(db, args.dataset, args.report)
    records, snapshot, summary = inspect()
    if args.command == "inspect":
        return {"artifacts": summary, "matches": sum(r["verified"] for r in summary)}
    candidate = normalize(records, snapshot)
    if args.command == "validate":
        return candidate.summary()
    if args.command == "verify":
        return verify(candidate, args.dataset)
    return ingest(candidate)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "inspect", help="Check registry, required bytes and optional availability"
    )
    commands.add_parser("validate", help="Validate and summarize without a database")
    load = commands.add_parser("load", help="Insert or verify a complete candidate")
    load.add_argument(
        "--local-test",
        required=True,
        action="store_true",
        help="Explicitly target the generated Compose ceii_test database",
    )
    for name, help_text in [
        ("verify", "Compare sources and all seven reports"),
        ("analyze", "Run native SQL on a stored dataset"),
    ]:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("--dataset", required=True, help="Exact version from validate")
        if name == "analyze":
            sub.add_argument("--report", choices=["all", *SQL], default="all")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(run(args), default=str, sort_keys=True, indent=2))
        return 0
    except Finding as error:
        print(json.dumps(error.issue), file=sys.stderr)
    except (OSError, SQLAlchemyError):
        print(
            "Check local files, Compose identity, constraints and migration state.",
            file=sys.stderr,
        )
    except ValueError as error:
        print(str(error), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
