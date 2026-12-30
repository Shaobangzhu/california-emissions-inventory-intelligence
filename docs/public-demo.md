# Riverside public demo

The [live demo](https://13.184.127.99/) presents an approved static snapshot of the 2023 Riverside County analysis. The [private pipeline](development.md#reopen-the-verified-explorer) remains the source of the calculations. The public web container has no API or database connection.

## Current deployment

**V1.2.1** is live on AWS Lightsail. [PR #14](https://github.com/Shaobangzhu/california-emissions-inventory-intelligence/pull/14) changed how Overview starts. The deployed [commit `79609aa`](https://github.com/Shaobangzhu/california-emissions-inventory-intelligence/commit/79609aa4c8dd7421a2c96e1fa10243d1a4bbe9b8) passed [CEII checks #31](https://github.com/Shaobangzhu/california-emissions-inventory-intelligence/actions/runs/52797845206). Local visual and regression acceptance passed.

The deployment replaced only the public web container with `ceii-public:79609aa`. It retained the V1.2 image `ceii-public:d6db1d8` for rollback and reused three read-only mounts.

| Public path | Purpose | Verification |
| --- | --- | --- |
| `/snapshot.json` | Reviewed monitoring and road dust results | SHA-256 `548b406d76ea3d6938331717ceb8b8f82f83ce240bcb9236a9467e8ab0bbf60b` |
| `/assets/ceii-wind-20231030T15Z.json` | NOAA HRRR wind at 15:00 UTC | SHA-256 `e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea` |
| `/runtime.json` | Restricted ArcGIS browser configuration | Matches the host file and returns `Cache-Control: no-store` |

Deployment verification passed for HTTPS, HTTP redirection, all five routes, the staged HTML and JavaScript entry point, both data digests, runtime headers and private route isolation. Verify live rendering separately using the [browser checks](#browser-checks).

## Accepted release

The following record covers the original V1 deployment.

- Deployed source commit `d3c228fff850c733b77834da046b18fe90b85b97`
- Public snapshot SHA-256 `548b406d76ea3d6938331717ceb8b8f82f83ce240bcb9236a9467e8ab0bbf60b`
- Owner acceptance **approved** with no findings. Browser checks covered desktop Chrome, mobile Safari over cellular, all five views, the live ArcGIS basemap, station interaction and scientific presentation.
- Deployment checks covered HTTPS, HTTP redirection, snapshot integrity, runtime response headers and private route isolation.

A new snapshot or changed scientific scope requires a new review.

## Wind overlay verification

The wind layer introduced in V1.2 has a separate [reviewed weather file](santa-ana.md#one-reproducible-field). The standard public build omits it. Keep the PM snapshot and its digest unchanged. Serve the wind JSON at the same origin under the exact path below. Keep the original GRIB records, build tools and screenshots out of the runtime image.

After deploying a wind-enabled candidate, run this read-only check from a terminal. It verifies the HTTPS response body so an HTML fallback or an outdated file fails even if the server returns HTTP 200.

```bash
(
  set -euo pipefail
  expected=e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea
  url=https://13.184.127.99/assets/ceii-wind-20231030T15Z.json
  actual=$(curl -fsS --max-time 20 "$url" | shasum -a 256 | awk '{print $1}')
  test "$actual" = "$expected" || { echo "Wind digest mismatch" >&2; exit 1; }
  echo "Wind asset verified"
)
```

## Browser checks

1. Open the [live Overview](https://13.184.127.99/) on desktop and mobile. Confirm that the 3D map opens automatically with north at the top, all six PM₁₀ annual averages visible and both **Station haze** and **Santa Ana Winds** enabled. Confirm Mecca reads 44.0 µg/m³. Check attribution and select both western stations on a phone.
2. Toggle haze and wind independently. Turning wind off must leave the PM values unchanged. Switch to **View in 2D** and back to **View in 3D**. Wind should stay off until you enable it or reopen Overview.
3. Open [PM₂.₅ daily peaks](https://13.184.127.99/?pm=fine&metric=peak) in a fresh tab. Expect three readings and three hollow markers with no haze. Compare the [reference views](santa-ana.md#visual-walkthrough).

## Configured local preview

To reproduce the public experience locally, use port 4173. The separate automated preview on port 18081 intentionally omits the ArcGIS key. Public Overview reads `/runtime.json` automatically after the monitoring snapshot is available. With a valid browser key, each new visit can request Esri basemap and elevation services, increasing usage and potential charges. Other routes make no map requests. Private research still requires explicit map activation.

On clu-msi-dev, use the existing restricted development key from the ignored web environment and the approved browser origin `http://127.0.0.1:4173`. Start in the repository root with port 4173 free. The following block rebuilds the public site, verifies both serving copies and serves the browser key from memory only. Do not run automated tests against this preview.

```sh
(
  set -eu
  pm=548b406d76ea3d6938331717ceb8b8f82f83ce240bcb9236a9467e8ab0bbf60b
  wind=e1132575c945d30d54c4fb6a786c86893173abf078767d688bae1a25b6b416ea
  cd apps/web
  VITE_ARCGIS_API_KEY='' npm run build -- --mode public
  cp "../../data/published/$pm.json" dist/snapshot.json
  cp "$HOME/.cache/ceii-wind/$wind.json" dist/assets/ceii-wind-20231030T15Z.json
  echo "$pm  dist/snapshot.json" | sha256sum -c -
  echo "$wind  dist/assets/ceii-wind-20231030T15Z.json" | sha256sum -c -
  unset VITE_ARCGIS_API_KEY
  node --input-type=module <<'JS'
import { loadEnv, preview } from "vite";
const arcgisApiKey = loadEnv("development", ".", "VITE_ARCGIS_API_KEY").VITE_ARCGIS_API_KEY?.trim();
if (!arcgisApiKey || arcgisApiKey.startsWith("YOUR_")) throw Error("Missing local browser key");
const server = await preview({
  mode: "public",
  preview: { host: "127.0.0.1", port: 4173, strictPort: true, cors: false,
    headers: { "Referrer-Policy": "strict-origin-when-cross-origin" } },
  plugins: [{
    name: "local-runtime",
    configurePreviewServer({ middlewares }) {
      middlewares.use((req, res, next) => {
        if (req.url !== "/runtime.json") return next();
        res.writeHead(200, { "Content-Type": "application/json", "Cache-Control": "no-store" });
        res.end(JSON.stringify({ arcgisApiKey }));
      });
    }
  }]
});
server.printUrls();
JS
)
```

Forward port 4173 privately from the client with `ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:4173:127.0.0.1:4173 clu-msi-dev`. Open [Overview](http://127.0.0.1:4173/) and [fine peaks](http://127.0.0.1:4173/?pm=fine&metric=peak). Use Ctrl+C in both terminals to stop.

Confirm the embedded scene starts north up, showing all six stations without focusing one. Disable wind, change the statistic, select **View in 2D** and return via **View in 3D**. Wind should stay off. Select **Return to locator** to close the SDK. Check [independent wind recovery](santa-ana.md) and the live terrain checks below.

## Generate on clu-msi-dev

Start at the repository root with the existing review environment, original archives and retained development database running. Follow the [ownership checks](development.md#reopen-the-verified-explorer) first. Expect this checkout, the generated loopback port, PostgreSQL 18, ceii_test for the database and role, and head 0002_estimation. Leave the private package and credentials in place. Never run migrations or api-check against this retained installation. Stop on any failed check.

```sh
export PATH="$PWD/.tools:$PATH" UV_CACHE_DIR="$PWD/.cache/uv" UV_PYTHON_INSTALL_DIR="$PWD/.tools/python"
export VITE_ARCGIS_API_KEY=''
umask 077
candidate() { (cd apps/api && uv run --offline --locked --group data python ../../research/public_demo.py "$@"); }
.tools/review/bin/python research/monitoring.py verify &&
candidate generate
```

[Generation](../research/public_demo.py) starts and closes a temporary loopback preview. The launcher checks the archived editions, database facts and monitoring projection. Status and every read must match the reviewed dataset, run and station version with publication false. Inventory-Version and Monitoring-Version travel separately. Missing or changed inputs stop generation. Restore the reviewed inputs or request a new edition review.

The allowlist keeps reported concentration tokens, blanks and days. It rounds display points to 0.01° and the [simplified county ring](../data/README.md#fields-and-qualifications) to 0.001°. Decimal checks cover both sizes separately, four road classes, all regional margins, signed differences against printed totals and eight one-input equation scenarios. Only the county and two Mojave Desert comparisons leave the generator. Reference figures are regression checks. The deterministic UTF-8 JSON retains decimal strings until display.

Keep the printed SHA-256 independently for review. The two ignored files are `data/published/<sha256>.json` and private `review-<sha256>.json` alongside it. The latter binds the inputs and scope revision. Generation refuses conflicting bytes. Verification recomputes both files without writing. Never select the latest file automatically or derive a new pin from a suspect copy.

## Verify and preview

Use the same root shell. Replace the placeholder with the expected digest from the independent record. Check that the loopback port and project are free or belong to this review.

```sh
export CEII_PUBLIC_SHA256='<independently recorded SHA-256>'
candidate verify "$CEII_PUBLIC_SHA256"
ss -ltn | grep ':18081 ' || true
docker compose ls -a
```

```sh
public_review() { docker compose --env-file /dev/null -p ceii-public-review -f compose.public.yaml "$@"; }
public_review config --quiet &&
public_review up -d --build --wait --wait-timeout 60 web
public_review ps
curl -fsS http://127.0.0.1:18081/snapshot.json | sha256sum
(cd e2e && CEII_PUBLIC_REVIEW=1 VITE_ARCGIS_API_KEY='' npm run test:e2e)
```

Expect one web container on 127.0.0.1:18081 and the same digest. The [standalone project](../compose.public.yaml) mounts one file read-only, checks the serving copy before every Nginx start and has no backend or private network attachment. The public target runs `npm run build -- --mode public` with Vite env files disabled and the key overridden to empty. Default builds keep the private client. Only the five routes, static assets, license notices, snapshot and optional runtime JSON are served.

The browser suite requires the keyless preview and the reviewed field at `~/.cache/ceii-wind/<wind-sha256>.json` on the test host. On a fresh host, save the [verified extractor output](santa-ana.md#one-reproducible-field) there under its digest. Playwright checks the file and intercepts the same-origin wind request with those bytes. It checks 1440 and 375 px, hard refreshes, selection, keyboard operation, fallback, blocked paths and malformed data. The SDK tests intercept the style and elevation services locally with dummy credentials, an empty basemap and synthetic tiles above and below sea level. They check the single 6× ground layer, displayed samples, station alignment, interaction and attribution. A 1920 × 950 expanded scene adds a synthetic ridge to check Banning visibility, natural occlusion and recovery. Screenshots stay in ignored `.cache/public-review/`. The ordinary [checks](development.md#run-checks-before-starting-interactive-servers) use synthetic fixtures and a separate disposable generated database.

**Live terrain regression check.** Use the [configured local preview](#configured-local-preview) with the approved snapshot. After terrain settles, confirm six stations on opening, expansion, resize and **Reset extent** on desktop and mobile for both pollutants and statistics. Check Banning (PM10 annual 21.8 µg/m³, 58 days, PM2.5 unreported), separate western haze, teal contrast, Topographic Base labels and relief across San Jacinto to Mecca. Rotate, tilt, zoom and pan, then check list focus, **Reset north**, attribution and the 3D-only note “Terrain vertically exaggerated 6× for visualization.” Synthetic tiles cannot establish live visibility or visual quality.

From a Mac, keep this private tunnel open in its own terminal.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:18081:127.0.0.1:18081 clu-msi-dev
```

Open [Overview](http://127.0.0.1:18081/), select Banning (58 days), then [fine peaks](http://127.0.0.1:18081/?pm=fine&metric=peak) (three reported). On this keyless port, Overview should automatically fall back to the local locator with haze, ranking and selection intact. **Retry 3D** and **View in 2D** should return to the locator without requesting wind. Refresh each route. Check Local travel and PM10 mass shares, the separate equation scenario baseline, opposite regional differences and source qualifications. Close the tunnel with Ctrl+C. On the MSI use the same shell to stop or restart only this preview.

```sh
public_review stop web
# Later, for the same image and selection
public_review start --wait web
```

## Local validation

On 2026-12-24 generation and verification used read-only queries against the retained PostgreSQL 18.7 database and the independently checked monitoring archive. The served digest matched after a restart. An incorrect digest blocked startup. A separate offline container served a read-only placeholder with no-store and returned 404 for the missing snapshot.

The [isolated reversal script](../scripts/check-reversal.sh) ran `sh scripts/api-check.sh` on a fresh generated PostgreSQL target with synthetic data. Web checks, research tests and the standard, private and public Chromium suites passed. A dummy `.env.local` marker was absent from a separate public build. These local suites simulated Esri responses. The original V1 production browser checks used the live basemap over HTTPS.

## Public release inputs

Retain the **keyless public web image**, the approved snapshot and separate wind JSON with their [expected digests](#current-deployment), and the web-only startup and Nginx configuration. Build off the 2 GB host. Exclude the review record, archives, private package, API, database, env files, caches and screenshots.

The shared browser key is visible to clients. Keep its existing basemap-styles-only privileges and exact approved local and production referrers. Leave port 18081 keyless. For production, use a host-only ignored `runtime.json` outside the build context with this one field.

```json
{ "arcgisApiKey": "YOUR_RESTRICTED_BROWSER_KEY" }
```

Mount just that file read-only at `/srv/site/runtime.json` with read permission for Nginx. Never mount an env file or put the value in build arguments, commands, logs, traces or screenshots. On public Overview entry and manual SDK activation, the client reads `/runtime.json` with no-store and sends only the origin as referrer to HTTPS Esri services. Keep local workers and visible attribution. Confirm live access, quotas, attribution and fallback separately on an approved origin.
