#!/bin/sh
# Run from the root. Keep the disposable credentials and volume for inspection.
set -eu
umask 077
test -z "${DOCKER_HOST:-}${DOCKER_CONTEXT:-}${COMPOSE_FILE:-}${PG_PORT:-}"
test "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" = "unix:///var/run/docker.sock"
mkdir -p .cache
dir=$(mktemp -d "$PWD/.cache/reversal.XXXXXXXX")
export COMPOSE_PROJECT_NAME="ceii02reversal$(basename "$dir" | cut -d. -f2 | tr '[:upper:]' '[:lower:]')"
test -z "$(docker ps -aq --filter label=com.docker.compose.project="$COMPOSE_PROJECT_NAME")"
test -z "$(docker volume ls -q --filter name="${COMPOSE_PROJECT_NAME}_pgdata")"
mkdir -p "$dir"/apps/api "$dir"/apps/web "$dir"/scripts "$dir"/data
cp compose.yaml "$dir/"
cp scripts/local.py scripts/api-check.sh scripts/init-test.sh "$dir/scripts/"
chmod 644 "$dir/scripts/init-test.sh"
cp apps/web/.env.example "$dir/apps/web/"
cp data/manifest.json "$dir/data/"
cp apps/api/.python-version apps/api/alembic.ini apps/api/pyproject.toml apps/api/uv.lock "$dir/apps/api/"
for tree in src tests migrations; do
  (cd apps/api && tar --exclude=__pycache__ -cf - "$tree") | (cd "$dir/apps/api" && tar -xf -)
done
cd "$dir"
port=$(python3 -c 'import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    print(sock.getsockname()[1])')
echo "Reversal checkout $dir project $COMPOSE_PROJECT_NAME port $port"
python3 scripts/local.py --pg-port "$port"
docker compose config --quiet
trap 'docker compose stop db' EXIT
docker compose up -d --wait --wait-timeout 90 db
test "$(docker compose port db 5432)" = "127.0.0.1:$port"
test "$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$(docker compose ps -q db)")" = "$dir"
db_read() {
  docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U ceii_test -d ceii_test -Atc "$1"
}
test "$(db_read 'SELECT current_database(),current_user')" = 'ceii_test|ceii_test'
tables="SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename<>'alembic_version'"
test "$(db_read "$tables")" = 0
(
  cd apps/api
  uv sync --locked --no-dev
  .venv/bin/python -c 'from importlib.util import find_spec
import asyncio
from ceii.main import create_app
async def startup():
    app = create_app()
    async with app.router.lifespan_context(app):
        assert {r.path for r in app.routes} == {"/ready", "/health"}
asyncio.run(startup())
assert find_spec("pandas") is None'
  .venv/bin/alembic upgrade head
  .venv/bin/alembic current --check-heads
  .venv/bin/alembic upgrade head
  .venv/bin/alembic check
)
test "$(db_read "$tables")" = 8
test "$(db_read "SELECT count(*) FROM pg_constraint WHERE conrelid='published_cell'::regclass AND contype='c'")" -ge 5
(cd apps/api && .venv/bin/alembic downgrade base)
test "$(db_read "$tables")" = 0
test "$(db_read 'SELECT count(*) FROM alembic_version')" = 0
echo "Downgrade verified. Re-upgrading before database tests."
sh scripts/api-check.sh
