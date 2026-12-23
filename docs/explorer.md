# CEII Explorer · private review

Use [fresh setup](../README.md#fresh-development-setup) for an unselected service or [reopen the verified explorer](../README.md#reopen-the-verified-explorer) for both selections. See [monitoring acquisition](../data/README.md#monitoring-archive), [API selection](api.md#prompt-05-integration) and [acceptance evidence](../reports/explorer.md). The common setting is Riverside County, California (06065), 2023. Monitor coverage and inventory coverage differ.

## Reading the five views

| Route | Evidence and units |
|---|---|
| Overview `/` | `monitoring/stations` supplies identities, coordinates, coverage, published annual arithmetic means and maximum 24-hour averages in µg/m³. Rank, leader, range, number reported and rank change use only reported sites for the active size and statistic. The separate road link uses inventory metadata, summary and roads. |
| Road dust `/road-dust` | Inventory `roads` and `summary` give baseline activity in million vehicle-miles/year, mass in US short tons/year, rank, travel and mass shares in percent and their difference in percentage points. Lead bars use Table 5 factors and the same county denominator for each respective quantity. Selection retains the original shares. `regions`, `cells`, `factors` and `comparisons` supply basin/district totals, road intersections, PM10 pounds per million vehicle-miles and differences against the stated reference. |
| How it works `/method` | The fixed PM10 worked example uses Local activity and a uniform published PM10 factor from `roads`, with 2,000 lb per US short ton. `methodology` explains allocation, inputs and Profile 471. The separate county experiment uses `sensitivity` engineering-equation PM10 baseline and variant masses, signed percent change, and one specified input change (percent or days). See [variants](sensitivity-analysis.md). |
| Data checks `/checks` | `summary`, `methodology`, `quality` and county/region `comparisons`. The diverging plot uses published-factor minus printed reference, divided by that reference, in percent. Differences in mass retain US short tons/year. Zero references have no relative percentage. Finding counts and classifications come from the selected run. See [validation limits](scientific-validation.md). |
| Sources `/sources` | Monitoring scope and qualifications come from the station payload and [source register](../data/monitoring.json). Inventory `sources` and status identify editions, provenance and permitted use. [Controlled downloads](data-export.md) retain the original precision and authorization fields. |

Use `?pm=fine` for PM2.5 and `/?metric=peak` for Highest day. Combine as `/?pm=fine&metric=peak`. Other values fall back to PM10 and annual average. The worked example stays PM10. The URL carries presentation choices only. AQS IDs are nine-character strings. Switching size keeps a reported selection or announces a switch to the highest reported site. Selection is local to the view.

A higher concentration at a monitor describes that site over its available days. Peak dates can differ. No surface, exposure, health ranking, compliance finding or attribution to roads follows. The modeled series describe uncontrolled primary entrained paved road dust. Count travel once. PM2.5 is included in PM10. Keep both CEII paths separate from CARB displayed cells and printed totals. Printed totals apply only to regions and county. The rounding bounds apply only to reconciling displayed reference cells with printed totals.

## Map and comparison scales

The local SVG uses longitude scaled by the cosine of the extent midpoint latitude and north-up latitude. Fit either the station extent or the simplified Census ring. Labels move independently of points. See [coordinate checks](../data/README.md#fields-and-qualifications). Markers and the ranked list share one selection. Users can select by keyboard, change extent, zoom, pan or reset without dragging.

Reported bars run from zero to the highest reported value. Color uses the nearest of five equally spaced steps across the reported range. Equal values share color and rank, with ties ordered by AQS ID and rank equal to one plus the number above. A single or constant value uses one color. Zero stays labeled even with a zero-width bar. Hollow symbols and a separate list identify unreported sites. No estimate fills a blank. Color is relative within the current selection. Road bars run from zero to the larger of 60% and the largest share. Scenario bars run from zero to 105% of the larger mass. Signed comparisons use a common absolute scale around zero.

## Request lifecycle and recovery

- The footer probes liveness and readiness independently. A ready database can still have both selections disabled. Check the two status routes before investigating missing research data. An unavailable inventory leaves observations usable. An unavailable monitoring snapshot leaves road analytics and their downloads usable.
- Each selection starts at its own status. Send the returned version unchanged on subsequent requests in `Monitoring-Version` or `Inventory-Version`. Validate response shape, identity, grain and applicable cohort before rendering. Coalesce matching in-flight reads and serialize inventory steps within each reader. Route changes abort old work. No persistent science cache. Read deadlines are eight seconds and downloads nine.
- A conflict or mismatched identity invalidates the affected reader, including downloads. One automatic restart begins at status. On repetition verify launch pins and use Retry. For invalid inputs restore a supported route. For unreachable, timed-out or malformed responses inspect both probes, private port forwarding, exact browser origins and the local API version. Check [target ownership](../README.md#conflicts-recovery-and-shutdown) before restarting a stopped database.
- A failed archive check requires the original registered bytes and matching projection. Run the offline checks again. Preserve any changed edition separately for review. Neither a new digest alone nor a ready probe can authorize use.

## Optional ArcGIS

The initial locator uses no third-party requests. Explore in ArcGIS with a configured development key loads [ArcGIS Maps SDK for JavaScript](https://developers.arcgis.com/javascript/latest/) 5.2.13 on demand. A 2D MapView projects geographic points to Web Mercator. A client-side [FeatureLayer](https://developers.arcgis.com/javascript/latest/references/core/layers/FeatureLayer/) retains text AQS IDs alongside unique integer object IDs. Only local graphics, renderer and highlight change. No hosted features or measurement uploads. The SDK assets and workers are served locally. The [Light Gray style](https://developers.arcgis.com/rest/basemap-styles/arcgis-lightgray-style-get/) needs network access. Preserve visible [attribution](https://developers.arcgis.com/javascript/latest/attribution/) and links. Do not proxy, archive or republish tiles.

Use a 64-bit WebGL2-capable browser. The [supported browser matrix](https://developers.arcgis.com/javascript/latest/system-requirements/) reviewed for this build lists Chrome and Edge 154+, Firefox 159+ or ESR 153, and Safari and iOS Safari 26+. A missing key, unsupported context, startup failure or timeout returns the visitor to the locator. Check graphics acceleration, allow local workers and verify the provider settings before retrying. An offline locator still requires access to the local preview and its data.

For authorized use only, review [API key authentication](https://developers.arcgis.com/documentation/security-and-authentication/api-key-authentication/), [service usage](https://developers.arcgis.com/documentation/mapping-and-location-services/mapping/basemaps/basemap-usage-styles/) and [licensing](https://developers.arcgis.com/javascript/latest/licensing/). Confirm quotas, applicable charges and terms with the account owner. Request only Basemaps (`premium:user:basemaps`). Restrict the developer key to the exact browser referrers in use, `http://127.0.0.1:5173` for development and `http://127.0.0.1:4173` for local preview. No wildcard hosts. If explicitly using localhost, match the corresponding localhost origins in both the provider settings and the [local API configuration](../README.md#run-interactively). Keep production domains and credentials separate.

Only the developer should set `VITE_ARCGIS_API_KEY` in ignored `apps/web/.env.local`. The root environment file is outside Vite's application directory. Restart Vite after a change. Vite embeds this value in browser code. Keep keyed builds, network URLs and traces private. No key is needed for tests or CI. From the root, with the selected API running and the chosen UI port privately forwarded, start development or create a keyless review build.

```sh
(cd apps/web && npm run dev -- --host 127.0.0.1 --port 5173)
(cd apps/web && VITE_ARCGIS_API_KEY='' npm run build && npm run preview -- --host 127.0.0.1 --port 4173)
```

Open http://127.0.0.1:5173/ for development. For a separately authorized keyed preview rebuild locally without the empty override and replace it with a keyless build after use. Never upload a keyed artifact. If access fails, check expiry, Basemaps privilege, exact referrer and service availability privately. No key value or signed request is needed in a bug report.
