# Production containers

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

## Scientific release gate for Step 06.5.4

The ordinary factory serves the explorer with disabled states. Readiness checks only `SELECT 1`. No migrations, imports or preview selections run here.

1. Obtain owner approval for scientific results, field-level redistribution, provenance and attribution. Pin an immutable release with source versions, published precision and separate modeled results and observed concentrations.
2. Provision the reviewed schema (currently `0002_estimation`) under separate ownership through a production procedure. Transfer only approved records, verify counts and fingerprints, and grant runtime schema USAGE and SELECT only on necessary relations. Keep test-only Alembic, `test_target()` and local archives out of this path.
3. Add explicit production selection for the inventory dataset and estimation run, and independently for the verified monitoring projection and digest. The current factory, local Host guards and inventory fingerprint enforce preview and `ceii_test` restrictions. Design a separate approved production identity and version policy, preserving local checks and both HTTP version handshakes. Recheck the [API contract](api.md) and scientific acceptance before release.

## Future Lightsail only

After separate approval, work in `/opt/ceii/app` as ubuntu. For first setup, set `envfile=.env.production` in that directory and run the credential generation block above with fresh host-only values. Reserve root-only `/opt/ceii/backups` for backups. Keep loopback binding initially. Build sequentially and watch available memory, swap and disk during the ArcGIS bundle build. Local testing does not establish capacity on a 2 GB host.

```sh
cd /opt/ceii/app
sudo docker compose --env-file .env.production -f compose.prod.yaml config --quiet
sudo docker compose --env-file .env.production -f compose.prod.yaml build api
sudo docker compose --env-file .env.production -f compose.prod.yaml build web
sudo docker compose --env-file .env.production -f compose.prod.yaml up -d --no-build --wait --wait-timeout 120
```

The default project is `ceii-prod`. Future public HTTP would require an explicit `CEII_WEB_BIND=0.0.0.0:80` and separate exposure review. HTTP is unencrypted. Plan DNS, certificates and HTTPS redirection before transmitting sensitive content. Same-origin routing needs no rebuild for host changes. Any later keyed basemap needs separate licensing review and restricted browser referrers for the chosen domain. See [optional ArcGIS](explorer.md#optional-arcgis).

## Superseded foundation hosting review

The retained Vercel and Render files are inactive. The following historical proposal is superseded by Lightsail and Compose.

No sync, provisioning, billing, migration, deployment or public URL is authorized. Validate against the current [Render Blueprint reference](https://render.com/docs/blueprint-spec), [Render schema](https://render.com/schema/render.yaml.json), [Vite guidance](https://vercel.com/docs/frameworks/frontend/vite) and [Vercel schema](https://openapi.vercel.sh/vercel.json) again before any approved setup. Schema validation cannot establish runtime availability, region capacity or billing.

- Vercel project root would be apps/web. Use Node 22, npm ci, npm run build and dist. Real files take priority over the SPA rewrite. Configure only the public HTTPS API origin in VITE_API_BASE_URL. Disable Git-triggered deployments before linking. Verify the built assets return proper content types, a deep link returns index.html and no credential appears in assets.
- Render root would be apps/api. The Blueprint pins Python 3.12.16 and uv 0.14.0 and runs the locked production environment. The platform supplies PORT. Set ORIGINS manually to comma-separated exact HTTPS web origins with no whitespace, wildcard, credentials, path or trailing slash. Reject uncontrolled preview origins. The Blueprint disables automatic deploy triggers. Health is process liveness. Require readiness independently before admitting traffic.
- The unexecuted proposal pairs Starter compute and Basic-256mb PostgreSQL 18 in Oregon. Review recurring non-sleeping compute, non-expiring database, separately billed 5 GB storage, retention, egress and recovery-instance charges. Storage increases may be irreversible. No free tier, HA or unlimited retention is assumed. Get recorded owner approval of region, current prices, spending limit, capacity and recovery objectives before connecting either host or syncing. A sync may create paid resources immediately.
- The internal connectionString reference avoids literal secrets. It can convey owner privileges. Before release replace the application binding with a restricted read login stored as a secret. Separate schema migration ownership from publication writes. Grant only CONNECT, schema USAGE and SELECT on approved views to runtime. Verify private networking, required TLS and role grants. Keep the external IP allowlist empty. Never use the local migration entrypoint remotely.
- Check [paid backup and PITR terms](https://render.com/docs/postgresql-backups) for the chosen workspace. Define recovery point and time objectives, retain encrypted logical exports separately and rehearse a restore to an isolated instance. Verify hashes, row counts, privileges, readiness and data version before approved cutover. Retain previous read endpoints and immutable publication for rollback, revert bindings and the frontend build together if checks fail. Revoke superseded secrets after verification. No recovery rehearsal has occurred.
