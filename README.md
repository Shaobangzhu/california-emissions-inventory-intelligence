# california-emissions-inventory-intelligence
An independent environmental engineering platform for California emissions inventory development, paved road dust estimation, scientific QA/QC, and geospatial analysis using Python, PostgreSQL, FastAPI, React, and ArcGIS.

## Current scope

**California Emissions Inventory Intelligence (CEII)** is independent research with no agency affiliation or endorsement. The [five-view explorer](docs/explorer.md) separates historical station measurements from modeled emissions. The private client retains both footer probes. The [read-only API](docs/api.md) can independently select a monitoring snapshot and PostgreSQL inventory analytics for private review. See the [feasibility review](research/scientific-data-feasibility.md) for the source decisions. No inventory has been published. Database readiness says nothing about scientific validity.

The study concerns uncontrolled primary PM10 and PM2.5 from entrained paved road dust in Riverside County, California, in 2023. See the [source registry](data/README.md), [architecture and roadmap](docs/architecture.md), [QA checklist](docs/qa.md), [deployment review](docs/deployment.md) and [local evidence](reports/foundation.md).

## Production containers for local review

For Step 06.5.6.4 use the [static public demo runbook](docs/public-demo.md). It generates one ignored review candidate offline and serves the keyless five-view build on `127.0.0.1:18081`. Publication still requires owner approval.

Follow the [isolated Compose runbook](docs/deployment.md) to build and test Nginx, FastAPI and PostgreSQL 18 on `127.0.0.1:8080`. Production keeps both selections disabled by default. The optional [private research demo](docs/deployment.md#private-research-demo) uses a pinned offline package, an isolated read-only inventory and a mounted station snapshot. The development setup below uses a separate Compose file and database.

## Fresh development setup

Use Linux, Git, Node 22 LTS from 22.13 (tested 22.23.4 with npm 10.9.9), uv 0.14.0, Python 3.12.16 via uv, Python 3.11+ for the standalone scripts, Docker Engine with Compose and a Chromium-capable host. First install requires public package access. Start in the checkout root on the reviewed branch. Commands assume a clean shell without inherited database, Compose, Vite or origin overrides. Keep each lock with its own project.

```sh
git status --short --branch
ss -ltn | grep -E ':(5173|4173|8000|55432)\b' || true
docker compose ls
docker ps -a --filter label=com.docker.compose.project=ceii01
docker volume ls --filter name=ceii01
uv python install 3.12.16 --no-bin
python3 scripts/local.py
docker compose config --quiet
docker compose up -d --wait --wait-timeout 90 db
docker compose exec -T db pg_isready -U ceii_dev -d ceii_dev
docker compose exec -T db psql -U ceii_test -d ceii_test -c 'SELECT 1'
(cd apps/api && uv sync --locked)
(cd apps/web && npm ci)
(cd e2e && npm ci && npx playwright install chromium)
```

Before generating credentials, confirm the project and ports are free. When using a project-local uv binary in .tools, set the following in each terminal at the root before running setup. A checkout with uv on PATH can omit this block.

```sh
export PATH="$PWD/.tools:$PATH" UV_CACHE_DIR="$PWD/.cache/uv" UV_PYTHON_INSTALL_DIR="$PWD/.tools/python"
```

The generator creates four ignored files with mode 0600 and refuses existing files. Compose reads root `.env`, the API reads `apps/api/.env` and test startup plus Alembic read only `CEII_TEST_URL` from `apps/api/.env.test` for their database. Vite reads `apps/web/.env` at build or dev startup. The examples describe formats, with blank passwords intentionally unusable. The test login is created only on initial database volume startup.

### Run checks before starting interactive servers

```sh
sh scripts/api-check.sh
(cd apps/api && uv run --locked python -m ceii.contract) | cmp - docs/openapi.json
VITE_ARCGIS_API_KEY='' sh scripts/web-check.sh
python3 research/worksheet.py --manifest
python3 -m unittest discover -s research
(cd e2e && VITE_ARCGIS_API_KEY='' npm run test:e2e)
```

The API check installs the locked data group, runs lint, format and strict mypy, checks the single Alembic head, upgrades ceii_test, checks revision and drift, then runs pytest with real PostgreSQL and synthetic inputs. Playwright starts and closes a test API and a fresh production build preview, refuses to reuse occupied ports and leaves the database running. See [scientific reproduction](data/README.md) for the separate real-file gate. The manifest-only command works without provider files.

## Offline Riverside benchmark

The [pipeline](docs/data-engineering.md), [schema](docs/database-schema.md), [SQL catalog](docs/sql-analytics.md) and [local evidence](reports/data-engineering.md) cover a local candidate only. Keep the default local Docker socket. Use the project-local exports above when needed. Existing checkouts reuse all four generated files. Never regenerate credentials on an initialized volume. Check the directory label and loopback port against this checkout before proceeding. Start only your own project.

```sh
git status --short --branch
docker compose config --quiet
docker compose ps -a
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' ceii01-db-1
docker compose up -d --wait --wait-timeout 90 db
docker compose port db 5432
docker compose exec -T db psql -U ceii_test -d ceii_test -Atc 'SELECT current_database(),current_user'
(cd apps/api && uv sync --locked --group data && uv run --locked --group data alembic upgrade head && uv run --locked --group data alembic current --check-heads)
```

Expect 127.0.0.1 on the generated port, ceii_test twice and 0002_estimation. Follow the [offline acquisition guide](data/README.md) before the real-file gate. Run from the root in one shell. Use the exact dataset identifier returned by validate. This value is for the reviewed edition.

```sh
inventory() { (cd apps/api && uv run --locked --group data python -m ceii.inventory "$@"); }
inventory inspect
inventory validate
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
inventory load --local-test
inventory verify --dataset "$id"
inventory analyze --dataset "$id" --report q05
inventory analyze --dataset "$id" --report all
inventory load --local-test
inventory verify --dataset "$id"
(cd apps/api && uv run --locked --group data python ../../research/acceptance.py)
.tools/review/bin/python research/activity.py
```

Only load can insert. Its second run should report `identical replay`. The acceptance script checks reviewed targets independently. The separate activity comparison requires the worksheet environment. See [reversal testing](docs/database-schema.md#reversal) for an isolated rehearsal. Stop only services you started, using the instructions below.

## Offline estimation

Start with the ownership, environment and archive checks in [Offline Riverside benchmark](#offline-riverside-benchmark). Existing 0001 installations need the forward upgrade above before ordinary inventory commands. Reuse the retained candidate after verification. On an empty installation load the source once with the inventory CLI. Run from the checkout root in the same shell.

```sh
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
runid=2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c
estimate_dust() {
  (command_name=$1; shift; cd apps/api && uv run --locked --group data python -m ceii.estimation "$command_name" --dataset "$id" "$@")
}
estimate_dust inspect
estimate_dust calculate --path published_factor
estimate_dust calculate --path engineering_equation
estimate_dust calculate --path all
estimate_dust reconcile
estimate_dust qa
estimate_dust sensitivity --scenario all
estimate_dust sensitivity --path engineering_equation --scenario S03_local_plus
estimate_dust load --local-test
estimate_dust load --local-test
estimate_dust verify --run "$runid"
estimate_dust analyze --run "$runid" --report all
(cd apps/api && uv run --locked --group data python ../../research/estimation_acceptance.py --dataset "$id" --run "$runid")
```

Only estimation load writes calculation facts. For a read-only review omit both loads. The second load should return `identical replay`. Verify checks 30 executions, 480 cells and 30 findings. Analyze also accepts q08 through q12 individually. Outputs use JSON with decimal strings. Use exit 0 for success, 1 for validation or local operation failure and 2 for invalid syntax. See [method](docs/emissions-methodology.md), [sensitivity results](docs/sensitivity-analysis.md), [validation](docs/scientific-validation.md) and [acceptance evidence](reports/area-source-estimation.md). These are local research candidates awaiting review.

## Local inventory API

The standard application keeps inventory disabled unless explicitly selected. Use the [preview runbook](docs/api.md#local-preview) only after verifying ownership, the archive and the retained candidate above. The database and data group are required for local preflight. From the root with the preceding `id` and `runid` values, run the independent HTTP gate first. It owns its temporary loopback port. The final command starts the interactive preview.

```sh
(cd apps/api && uv run --locked --group data python ../../research/api_acceptance.py --dataset "$id" --run "$runid")
python3 research/mobile_acceptance.py
(cd apps/api && uv run --locked --group data python -m ceii.preview --dataset "$id" --run "$runid")
```

Mobile acceptance separately requires the original registered export. It stores an ignored, versioned local aggregation. There is no mobile HTTP surface. See [analytics](docs/inventory-analytics.md), [exports](docs/data-export.md), [mobile findings](docs/mobile-source-analysis.md), [Prompt 05 integration](docs/api.md#prompt-05-integration) and the [milestone evidence](reports/inventory-analytics-api.md). Stop the preview with Ctrl+C before starting another service on the same port.

## Reopen the verified explorer

For a fresh source-only checkout follow [Fresh development setup](#fresh-development-setup), run the checks, then use [Run interactively](#run-interactively). Both scientific selections will be disabled. For a new research installation also complete the offline inventory and estimation sections above and the [monitoring acquisition procedure](data/README.md#monitoring-archive).

For this retained installation, start at the repository root. Use the project-local uv exports above where needed. Confirm the printed ownership directory equals this checkout and the port matches the generated loopback target. Expect ceii_test for both database and role. Stop on any mismatch. Never regenerate credentials.

```sh
docker compose config --quiet
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' ceii01-db-1
docker compose up -d --wait --wait-timeout 90 db
docker compose port db 5432
docker compose exec -T db psql -U ceii_test -d ceii_test -Atc 'SELECT current_database(),current_user'
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
runid=2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c
air=$(.tools/review/bin/python research/monitoring.py verify) &&
(cd apps/api && uv run --locked --group data python -m ceii.preview --dataset "$id" --run "$runid" --monitoring "$air")
```

In a second root terminal use the retained keyless build or rebuild as below. Forward ports 8000 and 4173 privately with VS Code Remote SSH. Open http://127.0.0.1:4173/ on the client. For optional developer basemap access see [ArcGIS setup](docs/explorer.md#optional-arcgis). Never forward PostgreSQL.

```sh
(cd apps/web && VITE_ARCGIS_API_KEY='' npm run build && npm run preview -- --host 127.0.0.1 --port 4173)
```

Use the [walkthrough and verification record](reports/explorer.md). Stop both terminal processes with Ctrl+C and stop only a database started for this session.

### Run interactively

Use separate terminals from the root. Start the API, then choose dev or built preview. These commands force keyless operation. For a privately authorized basemap follow the [developer procedure](docs/explorer.md#optional-arcgis).

```sh
(cd apps/api && uv run --locked uvicorn ceii.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log)
(cd apps/web && VITE_ARCGIS_API_KEY='' npm run dev -- --host 127.0.0.1 --port 5173)
(cd apps/web && VITE_ARCGIS_API_KEY='' npm run build && npm run preview -- --host 127.0.0.1 --port 4173)
```

Open http://127.0.0.1:5173 or http://127.0.0.1:4173 and inspect http://127.0.0.1:8000/health and http://127.0.0.1:8000/ready. With VS Code Remote SSH forward 8000 and the chosen UI port privately. No DB forwarding is required. If using localhost, add `ORIGINS=http://localhost:5173,http://localhost:4173,http://127.0.0.1:5173,http://127.0.0.1:4173` to the API file and use `VITE_API_BASE_URL=http://localhost:8000` in the web file. Restart API and rebuild. Match browser-visible host and ports exactly.

### Conflicts, recovery and shutdown

- If 55432 is busy, use `python3 scripts/local.py --pg-port 55433` on first setup after checking availability. The container still listens on 5432. To isolate a new volume set `export COMPOSE_PROJECT_NAME=ceii01review` before any Compose commands. Check names first. Do not share credentials or volumes across installations.
- For interactive port overrides change the CLI ports, corresponding ORIGINS and public API URL together and rebuild. Automated browser tests use fixed 4173 and 8000 and require them free. Keep other applications running and use a free isolated host if needed.
- Check `docker compose ps`, `docker compose port db 5432` and the readiness commands above. Never print expanded Compose configuration. If initialization failed or credentials were lost, preserve the old volume and files, restore matching secrets from secure storage or use a fresh directory and unused project name and port. Recreating a container does not change passwords in an existing volume.
- Use Ctrl+C in each interactive terminal. Confirm project ownership, then `docker compose stop db`. Restart with the same up command. Keep the named volume. If Chromium lacks host libraries use a supported preconfigured runner. No machine-wide installation is required by these scripts.
