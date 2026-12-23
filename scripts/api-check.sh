#!/bin/sh
set -eu
cd apps/api
uv lock --check
uv sync --locked --group data
run_api_check() {
  uv run --locked --group data "$@"
}
run_api_check ruff check .
run_api_check ruff format --check .
run_api_check mypy src tests
run_api_check python -m ceii.contract | cmp - ../../docs/openapi.json
run_api_check alembic heads
test "$(run_api_check alembic heads)" = '0002_estimation (head)'
run_api_check alembic upgrade head
run_api_check alembic current --check-heads
run_api_check alembic check
run_api_check pytest -ra
