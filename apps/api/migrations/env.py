"""Migrations run only inside a verified local Compose test transaction."""

from alembic import context

from ceii.estimation.schema import metadata
from ceii.local_db import connection

with connection(migration=True) as db:
    context.configure(connection=db, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
