"""Verify the archived edition before exposing any bytes to the parser."""

import hashlib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[5] / "data"
METHOD, PILOT, CONTEXT = (
    "raw/method.pdf",
    "processed/pilot.csv",
    "processed/context.json",
)
# SHA-256 of each complete canonical manifest record, including lineage and digest.
PINS = {
    METHOD: "cb75e9bcdc6f2b728b436ffeb30bf981f5a5391588c7d643a4de638e48ec3ddb",
    PILOT: "881d56c3afdd6ae67c7992e2cdbb1002b0f068f5b9bf053aa3bf920ed5b76c28",
    CONTEXT: "47e6c6ce623d61cc80261cc7d79bc626cab9f3e185e6287a19f03aaf942edc6f",
}
type Row = dict[str, Any]


class Finding(ValueError):
    def __init__(
        self,
        code: str,
        artifact: str,
        field: str,
        record: str = "file",
        detail: str = "Check the reviewed source contract",
    ) -> None:
        self.issue = {
            "code": code,
            "severity": "error",
            "artifact": artifact,
            "field": field,
            "record": record,
            "location": f"{artifact}#{record}",
            "description": detail,
        }
        super().__init__(code)


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def decode(raw: bytes, artifact: str) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> Row:
        if len(dict(pairs)) != len(pairs):
            raise Finding("duplicate_json_key", artifact, "object")
        return dict(pairs)

    try:
        return json.loads(raw.decode(), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise Finding("invalid_json", artifact, "document") from None


def check_bytes(item: Row, raw: bytes) -> None:
    name = item["path"]
    if len(raw) != item["bytes"]:
        raise Finding("wrong_size", name, "bytes")
    if hashlib.sha256(raw).hexdigest() != item["sha256"]:
        raise Finding("checksum", name, "sha256")
    signature = {".pdf": b"%PDF-", ".zip": b"PK\x03\x04", ".json": b"{"}.get(
        Path(name).suffix, b""
    )
    if not raw.startswith(signature) or (
        name == PILOT and not raw.startswith(b"year,geoid,")
    ):
        raise Finding("signature", name, "format")


def inspect(root: Path = DATA) -> tuple[dict[str, Row], dict[str, bytes], list[Row]]:
    root = root.resolve()
    manifest = "manifest.json"
    path = root / manifest
    if path.is_symlink() or not path.is_file():
        raise Finding("invalid_manifest", manifest, "path")
    entries = decode(path.read_bytes(), manifest)
    if not isinstance(entries, list):
        raise Finding("schema", manifest, "records")
    records: dict[str, Row] = {}
    snapshot: dict[str, bytes] = {}
    summary = []
    for i, item in enumerate(entries):
        try:
            name = item["path"]
            if not re.fullmatch(r"(raw|processed)/[\w-]+\.\w+", name):
                raise Finding("invalid_path", manifest, "path", str(i))
            file = root / name
            if file.parent.is_symlink() or file.is_symlink() or file.resolve() != file:
                raise Finding("unsafe_path", manifest, "path", str(i))
            if name in records:
                raise Finding("duplicate_artifact", manifest, "path", str(i))
            if (
                not re.fullmatch("[a-f0-9]{64}", item["sha256"])
                or type(item["bytes"]) is not int
                or item["bytes"] <= 0
                or datetime.fromisoformat(item["retrieved"]).utcoffset() != timedelta(0)
                or not all(
                    item[k].startswith("https://") for k in ("canonical", "final")
                )
                or not all(
                    isinstance(item[k], str) and item[k].strip()
                    for k in [
                        "agency",
                        "version",
                        "year",
                        "geography",
                        "units",
                        "selection",
                        "rights",
                        "schema",
                        "locator",
                        "history",
                        "access",
                        "status",
                    ]
                )
            ):
                raise ValueError
        except Finding:
            raise
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            raise Finding("manifest_schema", manifest, "record", str(i)) from None
        records[name] = item
        required = name in PINS
        if required and digest(item) != PINS[name]:
            raise Finding("edition_or_lineage", name, "metadata")
        present = file.is_file()
        if present:
            if file.stat().st_size != item["bytes"]:
                raise Finding("wrong_size", name, "bytes")
            raw = file.read_bytes()
            check_bytes(item, raw)
            if required:
                snapshot[name] = raw
        elif required:
            raise Finding("missing_required", name, "path")
        summary.append(
            {
                "path": name,
                "required": required,
                "verified": present,
                "version": item["version"],
                "history": item["history"],
                "bytes": item["bytes"],
                "sha256": item["sha256"],
            }
        )
    for name in PINS:
        if name not in records:
            raise Finding("missing_identity", manifest, name)
    return (
        {k: records[k] for k in PINS},
        snapshot,
        sorted(summary, key=lambda r: r["path"]),
    )
