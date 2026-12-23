"""Explicit local launcher. No test database fallback in the default factory."""

import argparse
import hashlib
import re
import subprocess
import sys

import uvicorn
from fastapi import FastAPI
from pydantic import SecretStr

from .api.monitoring import Projection, Stations
from .api.selection import Selection
from .config import Settings, test_target
from .main import create_app


def inventory(dataset: str, run: str) -> Selection:
    if Settings().environment != "development" or not all(
        re.fullmatch("[a-f0-9]{64}", x) for x in (dataset, run)
    ):
        raise ValueError("Expected local development and two explicit identifiers")
    checked = subprocess.run(
        [sys.executable, "-m", "ceii.attest", dataset, run],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    digest = checked.stdout.strip()
    if checked.returncode or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError(
            "Offline verification failed. Check the local target and candidate."
        )
    return Selection(dataset, run, digest)


def monitor(pin: str) -> Stations:
    if not re.fullmatch("[a-f0-9]{64}", pin):
        raise ValueError("Invalid monitoring identifier")
    checked = subprocess.run(
        [sys.executable, "-m", "ceii.monitor_archive", pin],
        check=False,
        capture_output=True,
        timeout=30,
    )
    if checked.returncode or hashlib.sha256(checked.stdout).hexdigest() != pin:
        raise ValueError(
            "Monitoring verification failed. Check the reviewed archive and projection."
        )
    projection = Projection.model_validate_json(checked.stdout)
    return Stations(version=pin, **projection.model_dump())


def preview(
    dataset: str | None, run: str | None, monitoring: str | None = None
) -> FastAPI:
    if (
        Settings().environment != "development"
        or (dataset is None) != (run is None)
        or (dataset is None and monitoring is None)
    ):
        raise ValueError("Expected a local inventory pair or monitoring identifier")
    selected = (
        inventory(dataset, run) if dataset is not None and run is not None else None
    )
    air = monitor(monitoring) if monitoring is not None else None
    cfg = Settings(
        database_url=SecretStr(test_target().render_as_string(hide_password=False))
    )
    return create_app(cfg, selection=selected, air=air)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset")
    parser.add_argument("--run")
    parser.add_argument("--monitoring")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(
        preview(args.dataset, args.run, args.monitoring),
        host="127.0.0.1",
        port=args.port,
        access_log=False,
        proxy_headers=False,
    )
