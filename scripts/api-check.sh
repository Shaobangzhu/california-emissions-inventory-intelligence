#!/bin/sh
set -eu
cd apps/api
uv lock --check
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -ra
uv run --locked alembic heads
uv run --locked alembic upgrade head
uv run --locked alembic current
