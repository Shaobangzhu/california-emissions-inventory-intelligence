"""Explicit local launcher. No test database fallback in the default factory."""

import argparse
import re
import subprocess
import sys

import uvicorn
from fastapi import FastAPI
from pydantic import SecretStr

from .api.selection import Selection
from .config import Settings, test_target
from .main import create_app


def preview(dataset: str, run: str) -> FastAPI:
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
    cfg = Settings(
        database_url=SecretStr(test_target().render_as_string(hide_password=False))
    )
    return create_app(cfg, selection=Selection(dataset, run, digest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(
        preview(args.dataset, args.run),
        host="127.0.0.1",
        port=args.port,
        access_log=False,
        proxy_headers=False,
    )
