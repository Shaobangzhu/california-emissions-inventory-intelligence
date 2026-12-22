"""This milestone permits only the dedicated local test target."""

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from ceii.config import test_target

engine = create_engine(
    test_target(),
    poolclass=NullPool,
    connect_args={"connect_timeout": 2, "options": "-c statement_timeout=5000"},
)
try:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()
