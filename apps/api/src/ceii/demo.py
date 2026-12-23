"""Private demo trust boundary. The manifest pin comes from offline preparation."""

from pathlib import Path
from typing import Literal

from pydantic import PositiveInt, model_validator

from .api.monitoring import Digest, Frozen, Projection, Stations
from .api.selection import SCOPES, Selection
from .inventory.schema import HEAD
from .inventory.sources import PINS, decode
from .monitor_archive import VERSION, checked

MOUNT = Path("/demo")


class Manifest(Frozen):
    format: Literal[1] = 1
    mode: Literal["private_demo"] = "private_demo"
    publication_authorized: Literal[False] = False
    geoid: Literal["06065"] = "06065"
    year: Literal[2023] = 2023
    edition: Literal["September 2026"] = "September 2026"
    revision: str = HEAD
    schema_sha256: Digest
    dataset: Digest
    run: Digest
    fingerprint: Digest
    monitoring: Digest = VERSION
    sources: dict[str, Digest] = PINS
    counts: dict[str, PositiveInt]
    files: dict[str, Digest]

    @model_validator(mode="after")
    def reviewed(self) -> "Manifest":
        if (
            self.revision != HEAD
            or self.sources != PINS
            or self.monitoring != VERSION
            or self.counts.keys() != SCOPES.keys()
            or set(self.files)
            != {"monitoring.json", *(f"inventory/{name}.csv" for name in SCOPES)}
            or self.files["monitoring.json"] != VERSION
        ):
            raise ValueError("Unexpected demo edition or file list")
        return self

    @property
    def selection(self) -> Selection:
        return Selection(self.dataset, self.run, self.fingerprint)


def manifest(root: Path, pin: str) -> Manifest:
    record = decode(checked(root / "manifest.json", pin), "manifest")
    if not isinstance(record, dict) or record.keys() != Manifest.model_fields.keys():
        raise ValueError("Incomplete demo manifest")
    return Manifest.model_validate(record)


def stations(root: Path, package: Manifest) -> Stations:
    raw = checked(root / "monitoring.json", package.monitoring)
    projection = Projection.model_validate_json(raw)
    return Stations(
        version=package.monitoring, mode="private_demo", **projection.model_dump()
    )
