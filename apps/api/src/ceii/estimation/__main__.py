"""Offline Section 7.9 benchmark. Only load writes to the generated test database."""

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, is_dataclass
from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError

from ceii.inventory.sources import Finding, Row
from ceii.local_db import connection

from .domain import EQUATION, PATHS, PUBLISHED, calculate, scientific
from .reconciliation import reconcile
from .sensitivity import definitions, execute
from .service import archive, batch, findings, identity, inputs, references, response
from .storage import SQL, analyze, persist, verify


def encode(value: object) -> object:
    if isinstance(value, Decimal):
        return str(value)
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise TypeError("Unknown result type")


@scientific
def run(args: argparse.Namespace) -> Row:
    for token in (args.dataset, getattr(args, "run", None)):
        if token is not None and not re.fullmatch("[0-9a-f]{64}", token):
            raise ValueError("Expected a 64-digit lowercase hexadecimal identifier")
    src = archive(args.dataset)
    if args.command == "load":
        return persist(src)
    with connection() as db:
        if args.command in ("verify", "analyze"):
            result = batch(db, src)
            if args.command == "verify":
                return verify(db, result, args.run)
            return analyze(db, result, args.run, args.report)
        data = inputs(db, src.candidate)
    header = identity(data, args.dataset)
    common = {
        **src.candidate.summary(),
        **header,
        "inputs": data,
        "ratio": data.ratio,
        "sources": {k: v["sha256"] for k, v in src.candidate.sources.items()},
        "method": "Section 7.9 p. 5 and Tables 1–8, Profile 471, printed shares. Uncontrolled primary PM.",
    }
    if args.command == "inspect":
        return {**common, "scenarios": {s.scenario: s.paths for s in definitions(data)}}
    paths = PATHS if args.path == "all" else (args.path,)
    baselines = {p: calculate(data, p) for p in paths}
    if args.command == "calculate":
        return {**common, "baseline": baselines}
    if args.command == "sensitivity":
        rows = []
        for case in definitions(data):
            if args.scenario not in ("all", case.scenario, case.scenario[:3]):
                continue
            for path in paths:
                if path in case.paths:
                    rows.append(
                        response(baselines[path], case, execute(data, path, case))
                    )
        if not rows:
            raise ValueError(
                "Unknown or unsupported scenario for this path. See inspect."
            )
        return {
            **common,
            "baseline": {p: b.county for p, b in baselines.items()},
            "executions": len(rows),
            "responses": rows,
        }
    comparisons = reconcile(
        (baselines[PUBLISHED], baselines[EQUATION]), references(src.candidate)
    )
    if args.command == "reconcile":
        return {**common, "comparisons": comparisons}
    return {**common, "findings": findings(src, comparisons), "table13": src.external}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in (
        "inspect",
        "calculate",
        "sensitivity",
        "reconcile",
        "qa",
        "load",
        "verify",
        "analyze",
    ):
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--dataset", required=True)
        sub.set_defaults(path="all")
        if name in ("calculate", "sensitivity"):
            sub.add_argument("--path", choices=["all", *PATHS], default="all")
        if name == "sensitivity":
            sub.add_argument(
                "--scenario", default="all", help="all, family or exact ID from inspect"
            )
        if name == "load":
            sub.add_argument("--local-test", action="store_true", required=True)
        if name in ("verify", "analyze"):
            sub.add_argument("--run", required=True)
        if name == "analyze":
            sub.add_argument("--report", choices=["all", *SQL], default="all")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(run(args), default=encode, sort_keys=True, indent=2))
        return 0
    except Finding as exc:
        print(json.dumps(exc.issue), file=sys.stderr)
    except (OSError, SQLAlchemyError):
        print(
            "Check local archives, Compose identity, migration, locks and constraints.",
            file=sys.stderr,
        )
    except (ValueError, ArithmeticError) as exc:
        print(str(exc), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
