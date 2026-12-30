<img src="apps/web/src/ceii-logo.svg" alt="CEII" width="118">

# California Emissions Inventory Intelligence

**[Explore Riverside County in 3D](https://13.184.127.99/)** · [Road dust estimates](https://13.184.127.99/road-dust) · [Local setup](#fresh-development-setup)

In 2023, **Mecca had the highest annual average PM₁₀ concentration** among six Riverside County monitors at **44.0 µg/m³**. Lake Elsinore ranked last by annual average but second by its highest daily average.

The live demo opens in ArcGIS 3D with **Station haze** and **Santa Ana Winds** on. Select a station to see its rank and how many days it reported data.

[![Six Riverside County monitors on 3D terrain with blue wind streamlines through the San Gorgonio Pass and Coachella Valley](docs/images/ceii-santa-ana.webp)](https://13.184.127.99/)

_V1.2 reference image · Labels show 2023 annual mean PM₁₀ in µg/m³. Blue lines show modeled wind on October 30, 2023 at 8 AM PDT. [View the V1.2.1 deployment record](docs/public-demo.md#current-deployment)._

## What do the blue lines show?

Follow the arrows near **Banning** and **Palm Springs**. They show the modeled wind direction at 8 AM during a Santa Ana event. Faster pulses indicate stronger modeled winds. The haze compares 2023 station statistics, which do not describe that hour. Its tilt illustrates wind direction only. CEII does not simulate particle transport or estimate pollution between monitors.

[Compare desktop and mobile views](docs/santa-ana.md#visual-walkthrough) · [Reproduce the NOAA HRRR analysis](docs/santa-ana.md#one-reproducible-field)

## Explore the stations in 3D

1. Open the [live map](https://13.184.127.99/) and turn off **Station haze** to isolate the wind. Expand the map and rotate the terrain to follow the flow through the mountain pass.
2. Select **Lake Elsinore** on the map or in the ranking. Switch from **Annual average** to **Highest day** to see its PM₁₀ rank change from **6th to 2nd**.
3. Turn haze back on and switch to **PM₂.₅**. Only three stations reported values. The other three have hollow markers and no haze.

<details>
<summary>View the full Overview dashboard with 3D station readings</summary>

![CEII Overview dashboard with PM₁₀ station rankings and 3D terrain](docs/images/ceii-dashboard.png)

</details>

Use **View in 2D** for the ArcGIS Light Gray map, **View in 3D** for terrain or **Return to locator** for the local map. Rankings stay available during startup. If mapping fails, the locator takes over and offers a retry. If only wind fails, select **Santa Ana Winds** to retry in the same scene.

### PM₁₀ rankings among six stations

| Station       | [Annual average PM₁₀](https://13.184.127.99/) | [Highest 24-hour average PM₁₀](https://13.184.127.99/?metric=peak) | Days reported |
| ------------- | --------------------------------------------: | -----------------------------------------------------------------: | ------------: |
| Mecca         |                              44.0 µg/m³ · 1st |                                                    306 µg/m³ · 1st |           360 |
| Lake Elsinore |                              20.8 µg/m³ · 6th |                                                    186 µg/m³ · 2nd |           362 |

Each station’s highest reading can fall on a different day. Check coverage when comparing sites. For example, Banning reported only 58 days of PM₁₀ measurements.

[Compare PM₂.₅ annual averages](https://13.184.127.99/?pm=fine) · [Compare PM₂.₅ daily peaks](https://13.184.127.99/?pm=fine&metric=peak) · [Trace the monitoring records](https://13.184.127.99/sources)

**Reading the map.** Terrain heights are exaggerated **6×** for visibility. Colors and haze compare station readings within the selected pollutant and statistic. They do not show pollution spreading between stations. The measurements include particles from many sources.

## Which roads contribute the most dust?

Local roads carried **7% of vehicle miles traveled** but accounted for **53.2% of modeled PM₁₀ from paved road dust** in Riverside County. The model assigns local roads a higher silt loading, which increases estimated dust emissions per mile.

- [Road dust](https://13.184.127.99/road-dust) compares travel and emissions shares. Local roads contributed 4,289 of the estimated 8,064 US short tons of PM₁₀ in 2023.
- [How it works](https://13.184.127.99/method) follows vehicle miles through the calculation using CARB’s published emission factors. A separate engineering model lets you vary one input at a time.
- The [data checks](https://13.184.127.99/checks) illustrate why county totals can hide regional differences. The modeled county estimate was 0.39% above the sum of printed regional totals, while two regional differences (−14.63% and +19.77%) partly offset each other.

The inventory estimates annual emissions in US short tons. It cannot determine how much road dust contributed to a station’s measured concentration in µg/m³. PM₂.₅ is included in PM₁₀, so adding the estimates would double-count fine particles.

## How CEII works

- **Interactive map** · The public Overview loads the ArcGIS Maps SDK for JavaScript automatically. Other routes skip the SDK. The [map implementation](apps/web/src/arc.ts) uses `MapView` for 2D and `SceneView` for 3D. A [custom elevation layer](apps/web/src/terrain.ts) scales valid terrain samples while preserving missing values. [Station markers](apps/web/src/StationMarks.tsx) stay anchored to the rendered terrain as the camera moves.
- **Wind field** · An [offline Python extractor](research/santa_ana.py) converts HRRR wind vectors to geographic east and north components. The [TypeScript renderer](apps/web/src/wind.ts) loads the separately served field after 3D startup when wind is enabled and traces streamlines over the displayed terrain.
- **Research workflow** · Python prepares the data, PostgreSQL checks and aggregates it, and a read-only [FastAPI service](docs/api.md) supports private review.
- **Public demo** · On AWS Lightsail, Nginx serves the web app, a reviewed snapshot and a separate wind file over HTTPS. The [public deployment](docs/public-demo.md#current-deployment) has no connection to the research API or database. The private explorer waits for manual map activation.

CEII is an independent research project with no agency affiliation or endorsement. It covers one county, one year and one modeled source category. The [scientific validation](docs/scientific-validation.md) documents the comparison with CARB’s printed values and the remaining uncertainties.

[Source registry](data/README.md) · [Feasibility review](research/scientific-data-feasibility.md) · [Explorer guide](docs/explorer.md) · [Architecture](docs/architecture.md) · [QA checklist](docs/qa.md) · [Foundation checks](reports/foundation.md)

## Production containers for local review

Use the [public demo runbook](docs/public-demo.md) to identify the released snapshot or reproduce the keyless preview on `127.0.0.1:18081`. For a clean checkout, start with [fresh development setup](#fresh-development-setup).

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
