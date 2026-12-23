"""Offline only. Verify original files and the exact reviewed projection."""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[4] / "data"
REGISTRY = "278d5c0ba11576244ab27b54b44b0c5a03a5b5d4821c315da53210d6942f123d"
COUNTY = "692e12c30c83adcaabdbac0d3954fafa55e1c89a24b36d95e72e02dff938652e"
VERSION = "a7cbbea6bde50f25060fa71c5cce61d044de40e6f43361dec1fbcf2873b4939e"


def checked(file: Path, digest: str, size: int | None = None) -> bytes:
    if file.is_symlink() or file.resolve() != file or not file.is_file():
        raise ValueError(f"Missing or redirected {file.name}")
    if size is not None and file.stat().st_size != size:
        raise ValueError(f"Wrong size for {file.name}")
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Edition mismatch for {file.name}")
    return raw


def registry(root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = json.loads(
        checked(root / "monitoring.json", REGISTRY)
    )
    return records


def originals(root: Path) -> dict[str, bytes]:
    raw = root / "raw"
    return {
        "county.zip": checked(raw / "county.zip", COUNTY, 83451409),
        **{
            r["file"]: checked(
                raw / "monitoring-2023" / r["file"], r["sha256"], r["bytes"]
            )
            for r in registry(root)
        },
    }


def artifact(root: Path) -> Path:
    return root / "processed" / f"monitoring-{VERSION}.json"


def verify(pin: str, root: Path = DATA) -> bytes:
    if pin != VERSION:
        raise ValueError("Unreviewed monitoring selection")
    originals(root)
    return checked(artifact(root), pin)


if __name__ == "__main__":
    sys.stdout.buffer.write(verify(sys.argv[1]))
