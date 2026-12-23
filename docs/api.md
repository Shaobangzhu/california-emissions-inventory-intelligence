# CEII read API v1

The [generated OpenAPI contract](openapi.json) specifies the response fields, query enums, defaults and headers. Interactive docs and the network schema remain disabled. Generate from the root after reviewing intentional changes.

```sh
(cd apps/api && uv run --locked python -m ceii.contract) > docs/openapi.json
(cd apps/api && uv run --locked python -m ceii.contract) | cmp - docs/openapi.json
```

## Local preview

Use the [root setup and ownership checks](../README.md#offline-riverside-benchmark). Preserve all existing credentials. Require a verified project directory, named volume, loopback port, PostgreSQL 18, ceii_test database and role, and revision 0002_estimation. Use the verified local archive and matching existing run. Never use the ordinary application database for migrations. From the root with the README uv environment and port 8000 free, run the following.

```sh
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
runid=2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c
(cd apps/api && uv run --locked --group data python -m ceii.preview --dataset "$id" --run "$runid")
```

Explicit launcher selection enables local research preview. Bad pins or failed offline verification prevent startup. The launcher binds 127.0.0.1, disables forwarded headers and access logs and accepts an optional `--port`. Use localhost or 127.0.0.1 in the browser. Ctrl+C exits. Keep SSH forwarding private. Never expose this process through a proxy or shared tunnel. The ordinary `ceii.main:create_app` reads DATABASE_URL for readiness and never falls back to the test URL. Production rejects preview selection.

## GET catalog

Use /api/v1/inventory/ before the short names. JSON objects carry metadata plus a rows array where indicated. Counts are hard bounds from the verified contract before filtering. There is no pagination or user sorting. Without a path filter, all applicable series are returned. Selecting a path restricts rows to that CEII calculation. A reference stays attached to its comparison.

| GET | Query keys | Result and maximum |
|---|---|---|
| /health | none | live process |
| /ready | none | ready or unavailable from the existing database probe |
| status | none | disabled or local_preview with version identifiers |
| metadata | none | scope, units, edition, computation, limitations |
| summary | pollutant, path | 8 county Aggregate rows |
| roads | pollutant, path, road | 24 road Aggregate rows |
| regions | pollutant, path, basin, district | 32 region Aggregate rows |
| cells | pollutant, path, basin, district, road, scenario | 64 calculated Aggregate rows, baseline by default |
| comparisons | pollutant, path, grain, basis, basin, district, road | Comparison rows, 12 county by default, 48 region, 24 road or 96 cell |
| factors | basin, district, road | 16 Factor rows comparing baseline engineering and published PM10 factors |
| sensitivity | pollutant, path, scenario | 56 ResponseDelta rows with matching baseline |
| quality | none | 30 Finding rows with evidence, interpretation and follow-up |
| methodology | none | allocation, equations, Profile 471, references and interpretation limits |
| sources | none | agency, title, URL, rights and locator plus 3 Source lineage rows |
| /api/v1/exports/inventory.csv and /api/v1/exports/inventory.json | pollutant, path, road | Up to 16 [road records](data-export.md) |

Case-sensitive values are PM10 or PM2.5, published_factor or engineering_equation, and Freeway, Major, Collector or Local. Basin and district filter the actual MD/MOJ, MD/SC, SC/SC and SS/SC pairs. Comparisons require the dimensions of the selected grain. Valid basis values are `published cells`, `printed totals` (county or region) or `published_factor` (engineering path only). The comparison field value_basis identifies the numerator series before subtraction. A null path and scenario identify the displayed road-cell sum compared with the printed total. The sensitivity route lists the exact variant identifiers and path applicability. Select an existing variant there or in cells. Only cells also accepts baseline. See [scientific semantics](inventory-analytics.md).

## Client sequence

Use a second terminal. Obtain status first. For preview, keep the returned version string unchanged as the Inventory-Version header on subsequent reads, including downloads.

```sh
base=http://127.0.0.1:8000
inv=$base/api/v1/inventory
curl -fsS "$base/health"
curl -fsS "$base/ready"
curl -fsS "$inv/status"
version=$(curl -fsS "$inv/status" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')
for endpoint in metadata summary roads regions cells comparisons factors sensitivity quality methodology sources
do
  curl -fsS -H "Inventory-Version: $version" "$inv/$endpoint"
done
curl -fsS -H "Inventory-Version: $version" "$inv/roads?road=Local&pollutant=PM10"
curl -fsS -H "Inventory-Version: $version" "$inv/regions?basin=MD"
curl -fsS -H "Inventory-Version: $version" "$inv/comparisons?grain=region&basis=printed%20totals&path=published_factor"
curl -fsS -H "Inventory-Version: $version" "$inv/cells?scenario=S03_local_plus&road=Local"
curl -fsS -H "Inventory-Version: $version" "$inv/sensitivity?scenario=S07_plus"
curl -i "$inv/summary?pollutant=NOx"
```

The version is the dataset digest, a dot and the run digest. The header is optional for individual requests. It never selects a version. Check response IDs as well. Never merge responses with unequal IDs. Discard outstanding results on change and start again at status.

| Status | Body or action |
|---|---|
| 200 | status can be disabled with publication_authorized false. Scientific reads require a selected inventory |
| 422 | `{"error":"invalid_request"}` for invalid inventory input including unknown, repeated or incompatible filters, bad version syntax or nonlocal preview Host |
| 409 | version_conflict for a different well-formed pair |
| 503 | inventory_disabled on scientific reads without selection, inventory_unavailable on failed snapshot checks, database_unavailable on connection, statement or deadline failure |
| 404 / 405 | not_found / method_not_allowed |
| 500 | internal_error. Stop rendering and investigate locally |

Errors use the same single error field except for the established readiness body and middleware CORS preflights. Availability can take precedence over filter validation. A 503 never represents a measured zero. No raw error text is returned.

## Operating boundaries

The selected request uses the shared two-connection pool, one second checkout and two second connect limits, two seconds per statement and a five second async deadline. Responses use no-store. Preview checks all scoped rows after the guarded preflight. No request reads provider files, runs Docker or submits calculations. Development uses the existing test owner inside read-only transactions. Local host and origin controls provide no user authentication.

A future publication needs an independently approved immutable release manifest, reviewed redistribution scope per field and explicit production selection. Extend the server selection mode and database identity policy only after approval. Preserve the version handshake and response grains. Use a separate non-owner role with CONNECT, schema USAGE and SELECT on the approved projections for the twelve relations in [selection.py](../apps/api/src/ceii/api/selection.py) and the revision marker. Restrict access to release rows. Deny creation, temporary objects, DDL, mutations and administrative privileges. Set default transactions read-only and a trusted search path. Review TLS, secret management, exact HTTPS origins, request limits, backups and restoration in Prompt 06.

## Prompt 05 integration

| View | Data and behavior |
|---|---|
| Overview | Check status independently of probes, then metadata and summary. Display one activity value and separate pollutant panels with explicit basis |
| Area Source Inventory | Use roads, regions, cells, comparisons and factors. Show server ranks, share gaps, signed residuals and units. Use sensitivity for the list of allowed path and variant pairs |
| Methodology | Show methodology, source edition, formula dimensions and sensitivity caveats |
| Data Quality | Present quality by scope with follow-up and the MD residuals. Keep the external Table 13 example separate |
| Reports & Sources | Show sources and rights. Fetch version-checked attachments only for authorized local review |

Retain exact decimal strings for details and export. Convert only for chart rendering. Distinguish null, zero and unavailable states. A map may join text county GEOID 06065 after independent geometry, vintage, projection and rights review. Basin and district form analytical keys without verified polygons. No neighborhood allocation is supported. Keep mobile UI absent pending a separate approved data contract.
