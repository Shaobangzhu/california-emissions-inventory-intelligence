"""Offline verification only. Never imported by the serving process."""

import sys

from sqlalchemy import Connection

from .api.selection import FINGERPRINT
from .estimation.service import Source, archive, batch
from .estimation.storage import verify
from .local_db import connection


def attest(dataset: str, run: str) -> str:
    source = archive(dataset)
    with connection() as db:
        return attest_snapshot(db, source, run)


def attest_snapshot(db: Connection, source: Source, run: str) -> str:
    dataset = source.candidate.dataset
    verify(db, batch(db, source), run)
    digest = db.scalar(FINGERPRINT, {"dataset": dataset, "run": run})
    if not isinstance(digest, str):
        raise TypeError("Incomplete inventory")
    return digest


if __name__ == "__main__":
    print(attest(sys.argv[1], sys.argv[2]))
