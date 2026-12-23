"""Offline verification only. Never imported by the serving process."""

import sys

from .api.selection import FINGERPRINT
from .estimation.service import archive, batch
from .estimation.storage import verify
from .local_db import connection


def attest(dataset: str, run: str) -> str:
    source = archive(dataset)
    with connection() as db:
        verify(db, batch(db, source), run)
        digest = db.scalar(FINGERPRINT, {"dataset": dataset, "run": run})
        if not isinstance(digest, str):
            raise TypeError("Incomplete inventory")
        return digest


if __name__ == "__main__":
    print(attest(sys.argv[1], sys.argv[2]))
