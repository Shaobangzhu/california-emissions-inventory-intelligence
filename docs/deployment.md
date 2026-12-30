# Production containers

For the public portfolio site use the [standalone static review](public-demo.md). The private stacks below retain their original access limits and must stay off the public origin.

[compose.prod.yaml](../compose.prod.yaml) stands alone. Only `web` publishes a port. Nginx serves the compiled React routes and proxies the original host, path, query and version headers for the probes and API to `api:8000`. Docker DNS refreshes the upstream after replacement. One non-root Uvicorn worker uses the standard factory and a two-connection pool to `db:5432` on the default project network.

The web build uses `VITE_API_BASE_URL=same-origin` and an empty ArcGIS key. Both clients resolve the browser origin at page load. With `ENVIRONMENT=production` and `ORIGINS=same-origin`, FastAPI omits CORS middleware. Explicit production origin lists still require HTTPS. Development keeps its separate URL and loopback origins.

## Local review

Use Linux with Docker Engine, BuildKit, Compose v2 or newer, OpenSSL, curl, a browser and package registry access. Start at the repository root. Choose a free loopback port and an unused project name. Check stopped containers and retained volumes too.

```sh
unset COMPOSE_PROJECT_NAME CEII_OWNER_PASSWORD CEII_API_PASSWORD CEII_WEB_BIND
project=ceii0653review
envfile=".cache/$project.env"
docker compose ls -a
docker ps -a --filter "label=com.docker.compose.project=$project"
docker network ls --filter "name=$project"
docker volume ls --filter "name=$project"
ss -ltn | grep ':8080 ' || true
```

For a **new** project only, generate the two different passwords in [.env.production.example](../.env.production.example) format. The optional `CEII_WEB_BIND` defaults to `127.0.0.1:8080`. If needed set another loopback port in the private file and adjust checks below. Never reuse development credentials or overwrite a matching file.

```sh
mkdir -p .cache
(
  set -euC
  umask 077
  owner=$(openssl rand -hex 32)
  runtime=$(openssl rand -hex 32)
  printf 'CEII_OWNER_PASSWORD=%s\nCEII_API_PASSWORD=%s\n' "$owner" "$runtime" > "$envfile"
)
```

Use the same project and private file on each subsequent run. Keep the file at mode 0600. Shell values override the file. Avoid shell tracing, expanded Compose output and unfiltered container inspection. Anyone with Docker access can read runtime secrets.

```sh
review() { docker compose --env-file "$envfile" -f compose.prod.yaml -p "$project" "$@"; }
review config --quiet
review build api && review build web
review up -d --no-build --wait --wait-timeout 120
review ps
for path in health ready api/v1/inventory/status api/v1/monitoring/status; do
  curl -i --max-time 7 "http://127.0.0.1:8080/$path"
  echo
done
```

Expect three running services, only `127.0.0.1:8080->80`, HTTP 200 with `live` and `ready`, and two disabled selections with `publication_authorized=false`. Visit [Overview](http://127.0.0.1:8080/), follow all five links, refresh [Road dust](http://127.0.0.1:8080/road-dust?pm=fine) and retry the footer probes. Check desktop and mobile, the logo, disabled messages and same-origin requests. No external basemap is required.

## Persistence and recovery

PostgreSQL 18 mounts `<project>_pgdata` at `/var/lib/postgresql`. On the first empty volume only, `ceii_owner` bootstraps `ceii_prod` and [init-prod.sh](../scripts/init-prod.sh) grants `ceii_api` only CONNECT for the readiness query. Use exactly 64 lowercase hex characters per password for URL safety. Editing the file cannot rotate an initialized role. Preserve the matching secrets and volume together. A named volume still needs a separate backup before real data use.

- After verifying project ownership, use `review stop` to pause and `review start --wait --wait-timeout 120` to resume. Use `review down` to remove the containers and network while retaining data. Never add `-v`. Repeat the up command to recreate, building first after code changes.
- If startup fails, check `review ps -a`, the selected port, file permissions and `review logs --tail 30 db api` privately. Preserve any failed initialization for inspection. Restore matching credentials or choose a fresh project.
- A 502 during API replacement may need a few seconds for startup and DNS refresh. The API healthcheck uses liveness. A database outage keeps the UI available with HTTP 503 on readiness. After database replacement a stale pooled connection can fail once. Retry the footer and check `/ready` for 200.

## Private research demo

Use a **fresh** project and the loopback-only local review above, for example `project=ceii0654review`. Check ownership and available ports first. Use a Compose version supporting `!override` and `run --env-from-file` (tested with v5.7.1). Keep the production project separate from development. The base Compose file alone always leaves both selections disabled, including after import.

### Verify and prepare on the development host

From the root use the [retained installation checks](development.md#reopen-the-verified-explorer) and local uv exports. Confirm this checkout, the generated loopback port, `ceii_test` database and role, PostgreSQL 18 and head `0002_estimation`. Keep the existing archive, credentials and volume. Stop on any mismatch. Run the following read-only gates before creating the package. Use the existing review environment. No acquisition or scientific load is needed.

```sh
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
runid=2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c
science() { (cd apps/api && uv run --locked --group data python "$@"); }
science -m ceii.inventory validate
science -m ceii.inventory verify --dataset "$id"
science -m ceii.estimation verify --dataset "$id" --run "$runid"
science ../../research/acceptance.py
science ../../research/estimation_acceptance.py --dataset "$id" --run "$runid"
.tools/review/bin/python research/monitoring.py verify
.tools/review/bin/python research/monitoring_acceptance.py
pin=$(science -m ceii.demo_transfer prepare "$id" "$runid") &&
  science -m ceii.demo_transfer verify "$pin" && printf '%s\n' "$pin"
```

Compare identifiers, versions and row counts with the [inventory evidence](../reports/area-source-estimation.md) and [projection evidence](../reports/explorer.md). Preserve the preparation digest independently. Never derive a replacement pin from an untrusted copy. Preparation attests and exports one repeatable-read snapshot. PostgreSQL COPY CSV preserves NUMERIC scale, nulls, JSONB and UTC timestamps. Only the twelve scoped tables and their declared columns are included. The three registry entries contain relative references. No referenced archives are copied. The ignored `data/demo/` contains `manifest.json`, `inventory/*.csv` and the checked projection `monitoring.json`. Keep the directory private (0700). Identical preparation verifies the existing package. A different or incomplete directory stops preparation without replacement.

### Provision once, import and review

Keep the same `project`, `envfile` and `review` function from Local review. For a newly generated private file only, append the trusted manifest digest once. Leave existing credentials and pins intact. Use a clean shell without exported Compose or CEII overrides.

```sh
test "${#pin}" = 64 && ! grep -q '^CEII_DEMO_SHA256=' "$envfile" &&
  printf 'CEII_DEMO_SHA256=%s\n' "$pin" >> "$envfile"
demo() { docker compose --env-file "$envfile" -f compose.prod.yaml -f compose.demo.yaml -p "$project" "$@"; }
demo config --quiet
review up -d --no-build --wait db
sh scripts/demo-db.sh "$project" "$envfile" provision
sh scripts/demo-db.sh "$project" "$envfile" import
sh scripts/demo-db.sh "$project" "$envfile" import
demo up -d --no-build --wait --wait-timeout 120
demo ps
```

The script checks the local Docker socket, project, directory, DB container, private network and volume. A transient API image uses the owner credential and read-only package mount. Provisioning requires an empty application schema. It uses the existing SQLAlchemy definitions and compares the resulting schema with the migrated source before recording the revision. Alembic stays test-only. Import locks all target relations, applies COPY in dependency order, checks counts, scoped fingerprint and byte-for-byte re-export, then commits. Expect `imported` and then `identical replay`. A mismatch rolls back. Inspect the package, pin and target instead of deleting records or running provision again.

Only the overlay selects science. It replaces web bindings with `127.0.0.1` and `CEII_DEMO_PORT` (default 8080). Always apply it to the entire isolated stack. The factory reads `CEII_DEMO` (`both` in the overlay, also `inventory` or `monitoring`) and `CEII_DEMO_SHA256`. Both files must exist for the read-only mounts. The runtime sees only the manifest and projection. The API verifies the production identity at startup and validates the inventory on each read. The monitoring projection is validated once when selected. The API role defaults to read-only and has CONNECT, public schema USAGE and SELECT on the twelve tables and revision only. A failed selection can return 503 with healthy probes. Correct the input and recreate the API. Never turn the private overlay into a public service.

```sh
for path in health ready api/v1/inventory/status api/v1/monitoring/status; do
  curl -fsS "http://127.0.0.1:8080/$path"
  echo
done
science ../../research/api_acceptance.py --dataset "$id" --run "$runid" --demo-port 8080
(cd e2e && CEII_BROWSER_DEMO_PORT=8080 VITE_ARCGIS_API_KEY='' npm run test:e2e)
```

Expect live, ready and two `private_demo` selections with publication false. The development gate compares Nginx responses with the retained SQL facts and verified projection. The Chromium gate saves private screenshots under `.cache/demo-review/`. Forward only the web port privately. Check the six locator points, three unreported fine values, road ranking, worked example, regional differences, unresolved Table 13 and disabled downloads. No ArcGIS key is required.

Use `demo stop` and `demo start --wait --wait-timeout 120` to pause and resume. Recreate with the same demo up command plus `--force-recreate`. Recheck both versions. To disable science run `review up -d --no-build --wait` with a loopback binding. Re-enable with the demo up command. Neither startup path provisions or imports. Preserve the matching volume, private file and package.

### Local validation record

On 2026-12-23 the source gates used the retained PostgreSQL 18 test database. A fresh Compose volume hosted a separate real PostgreSQL 18.7 target. Identical replay, rollback on incomplete data, runtime write rejection, independent selections, disabled exports and version conflicts were checked. The HTTP gate matched the retained SQL facts and archived projection after stop/start and container replacement. Chromium exercised all five views through Nginx at 1440 and 390 pixels. These checks establish local engineering readiness only.

## Earlier private Lightsail proposal

After owner approval for private transfer, use `/opt/ceii/app` for the tracked app build inputs, both production and demo Compose files and `scripts/{init-prod,demo-db}.sh`. Keep `/opt/ceii/backups` private for separate backups. Transfer only the verified private package to `data/demo/` through an approved secure channel. Never commit it or include it in a build context. Leave development credentials, review environments, raw files, other extracts, screenshots and notes on the development host. Generate fresh host-only passwords in a 0600 `.env.production` and use the independently recorded manifest pin. Preserve mount permissions. Follow Local review and the one-time provisioning instructions with that file and a fresh project. Build sequentially and watch RAM, swap and disk during the ArcGIS build. Local checks do not prove capacity on a 2 GB instance.

Keep loopback binding and use private forwarding. Before any public distribution, obtain owner scientific acceptance, field-level redistribution and attribution decisions for agency, station, map and modeled data, and review licensing, access, backups, DNS and HTTPS. Checksums and successful computation confer no publication rights. The private demo provides no user authentication. The analytical API still serves research values even though attachments are blocked.

## Superseded foundation hosting review

The retained Vercel and Render files are inactive. The following historical proposal is superseded by Lightsail and Compose.

No sync, provisioning, billing, migration, deployment or public URL is authorized. Validate against the current [Render Blueprint reference](https://render.com/docs/blueprint-spec), [Render schema](https://render.com/schema/render.yaml.json), [Vite guidance](https://vercel.com/docs/frameworks/frontend/vite) and [Vercel schema](https://openapi.vercel.sh/vercel.json) again before any approved setup. Schema validation cannot establish runtime availability, region capacity or billing.

- Vercel project root would be apps/web. Use Node 22, npm ci, npm run build and dist. Real files take priority over the SPA rewrite. Configure only the public HTTPS API origin in VITE_API_BASE_URL. Disable Git-triggered deployments before linking. Verify the built assets return proper content types, a deep link returns index.html and no credential appears in assets.
- Render root would be apps/api. The Blueprint pins Python 3.12.16 and uv 0.14.0 and runs the locked production environment. The platform supplies PORT. Set ORIGINS manually to comma-separated exact HTTPS web origins with no whitespace, wildcard, credentials, path or trailing slash. Reject uncontrolled preview origins. The Blueprint disables automatic deploy triggers. Health is process liveness. Require readiness independently before admitting traffic.
- The unexecuted proposal pairs Starter compute and Basic-256mb PostgreSQL 18 in Oregon. Review recurring non-sleeping compute, non-expiring database, separately billed 5 GB storage, retention, egress and recovery-instance charges. Storage increases may be irreversible. No free tier, HA or unlimited retention is assumed. Get recorded owner approval of region, current prices, spending limit, capacity and recovery objectives before connecting either host or syncing. A sync may create paid resources immediately.
- The internal connectionString reference avoids literal secrets. It can convey owner privileges. Before release replace the application binding with a restricted read login stored as a secret. Separate schema migration ownership from publication writes. Grant only CONNECT, schema USAGE and SELECT on approved views to runtime. Verify private networking, required TLS and role grants. Keep the external IP allowlist empty. Never use the local migration entrypoint remotely.
- Check [paid backup and PITR terms](https://render.com/docs/postgresql-backups) for the chosen workspace. Define recovery point and time objectives, retain encrypted logical exports separately and rehearse a restore to an isolated instance. Verify hashes, row counts, privileges, readiness and data version before approved cutover. Retain previous read endpoints and immutable publication for rollback, revert bindings and the frontend build together if checks fail. Revoke superseded secrets after verification. No recovery rehearsal has occurred.
