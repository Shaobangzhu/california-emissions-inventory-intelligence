# Verification and traceability

Use the [setup](../README.md) on a disposable project. Run `sh scripts/api-check.sh`, `sh scripts/web-check.sh` and `(cd e2e && npm run test:e2e)`. A missing test URL or failed real probe fails the API suite. Inspect pytest -ra for skips. No retry or remote provider access is needed for the browser scenarios. The first scenario uses real responses and axe, the second intercepts a single 503 at mobile width. Tool downloads and package resolution still need network access.

| Question | Evidence and check | Residual gap |
|---|---|---|
| Can the API survive failure? | apps/api/tests/test_app.py and real stop/start below | Production networking |
| Does the page use the real DB? | e2e/service.spec.ts, test_app factory, SELECT 1 | Hosted CORS and latency |
| Can users recover? | App.test.tsx, focus and Enter in Playwright, axe | Human assistive technology review |
| Is the service reproducible? | Lock hashes, clean run in reports/foundation.md and checks.yml | Remote runner |
| What was the historical hosting proposal? | render.yaml, apps/web/vercel.json, docs/deployment.md | Approval and provider validation |
| Are inputs traceable? | data/manifest.json, data/README.md and worksheet.py --extract | Redistribution and revision review |
| Is arithmetic consistent? | research/scientific-data-feasibility.md, worksheet.py and test_worksheet.py | Table 13 Major and hidden precision |
| Are geometry and mobile comparable? | Optional archive and CSV checks in worksheet.py | Subcounty geography, activity reconciliation |

## Owner checklist

1. Verify Git branch, base and untracked paths. Review every proposed file before staging. Confirm no generated environment, original, extracted row file or secret is included. Check `git diff --check` and separately inspect untracked files.
2. Start the API and production preview from README.md. Open http://127.0.0.1:4173. Inspect GET /health and /ready and JS/CSS responses in developer tools. Expect 200 and the matching one-field schemas. Confirm the inventory is unpublished, focus is visible with Tab and Enter activates Retry check. Inspect at desktop and 375 px. Check screen-reader announcement on state change.
3. Only on a private disposable instance with no other clients, verify `docker compose ps db`, `docker compose port db 5432` and `docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' ceii01-db-1` match the intended directory, ceii01 and 127.0.0.1:55432. Check `docker compose exec -T db psql -U ceii_test -d ceii_test -Atc 'SELECT current_database(), current_user'`. Both fields must be ceii_test. If ownership is unclear, skip the stop test and use the controlled browser scenario.
4. Run `docker compose stop db` only for that verified isolated service. Use `curl -i --max-time 7 http://127.0.0.1:8000/health` and the same command for /ready. Expect live 200 and sanitized unavailable 503. Tab and Enter should announce the database failure. Always restore with `docker compose up -d --wait --wait-timeout 90 db`, then retry and expect ready 200. End interactive processes and stop only your own service. Retain volumes.
5. Follow data/README.md. Check the cover and PDF hash. Read p. 5 exponents, p. 7 Riverside, pp. 10–11 both MD rows, p. 13 scaling, pp. 14–15 factors, pp. 23–26 reference cells and p. 33 Step 6 visually. Compare MD/MOJ Freeway 19.21 and 2.88 and Major 31.01 in the external example. Confirm report denominators and units. Check Caltrans PDF page 93 and EMFAC lines 1–12. Record any changed source as a separate version.

## Policy

Reject incomplete, duplicate, nonfinite, negative, cross-vintage or unit-incompatible inputs. Preserve reported zero, missing and suppressed distinctly. Missing or suppressed measurements block arithmetic and retain the original token in the raw record. Require separate share sums, nested particle bounds, conservation and a named reference per difference. Report exceptions even when aggregate impact is small. Never approve scientific work from application tests. Review dependency advisories separately for deployed and development packages before promotion.

## Local inventory verification

Follow the [root commands](development.md#offline-riverside-benchmark) and compare with the [evidence report](../reports/data-engineering.md). For a read-only review of a running instance omit upgrade and both loads. Inspect Q01 for the three hashes, Q02 for an empty array, Q03 for the MD/MOJ Freeway allocation, Q04–Q06 for each aggregation basis and Q07 for the five recorded findings. A replay on the same verified target is safe after verify succeeds. Preserve discrepancies.

- `test_pipeline.py` checks manifest pins, synthetic file errors, scope, page order, decimals, pollutant order, duplicate keys, joins and routing. It needs no provider files.
- `test_postgres.py` runs the actual seven SQL resources. It checks concurrent insert versus replay, row versions, a failure injected after inserts, preservation across connections, isolation, constraints, missing facts, equal counts with wrong keys and safe zero denominators. Each run owns a unique synthetic version. Cleanup filters on those identities and the synthetic agency.
- `research/acceptance.py` is intentionally outside pytest discovery. It reads the verified sources and test database, checks the exact reviewed inputs, road and region values, county residuals, example allocation and displayed percentages. A failing real-file gate blocks scientific acceptance regardless of CI.
- Run `sh scripts/check-reversal.sh` only for a separate integration rehearsal. See [reversal](database-schema.md#reversal). Never downgrade a retained candidate.

## Estimation gates

Use the [runbook](development.md#offline-estimation). Compare the archive, retained rows and all Q01–Q07 results before computing. Keep the independent [real-file gate](../research/estimation_acceptance.py) separate from CI. Inspect Table 13 intervals and the two MD regional residuals in addition to county totals. See [decision rules](scientific-validation.md#decision-rules).

- The API gate includes test_estimation.py for hand cases, higher precision powers, units, perturbed decimal context, zero and invalid inputs, invariance, unequal regional factors and every experiment. The positive and negative transfer tests use the receiving and donating margins independently.
- test_estimation_db.py verifies concurrency, conflicts, rollback, constraints, source corruption rejection, zero denominators, multiple synthetic versions and Q08–Q12 against PostgreSQL. It owns only its artificial datasets. The separate reversal script tests both directions with throwaway data.
- For any mismatch retain the archive, configuration and database. Investigate version selection, units and input integrity before attributing a residual to display rounding or assumptions. Never tune parameters to force a match.

## Inventory HTTP gates

Run the [local API commands](development.md#local-inventory-api) after both prior acceptance procedures. The new HTTP gate owns a temporary IPv4 loopback socket. It requests the selected version, checks persisted facts through a separate guarded connection, rebuilds margins at 100 decimal digits, compares Q03–Q06 and Q08–Q12, and checks CSV against JSON. Expected counts are 8 county, 24 road, 32 regional and 64 calculated cell rows, 180 comparisons, 16 factors, 56 responses, 30 findings and 16 paired export records. Run [mobile acceptance](mobile-source-analysis.md) separately when the original is present.

The ordinary API check compares offline OpenAPI generation byte for byte. The [integration suite](../apps/api/tests/test_inventory_api.py) uses randomly isolated synthetic versions, a real PostgreSQL statement timeout and an attempted no-row write. The reversal script repeats the suite in a separate generated project and validates all routes in a locked installation without Pandas. CI needs no provider files. Review advisories with the following commands from the root.

```sh
mkdir -p .cache
(cd apps/api && uv export --locked --group data --no-emit-project --format requirements-txt > ../../.cache/ceii04-requirements.txt && uv tool run pip-audit --require-hashes -r ../../.cache/ceii04-requirements.txt)
(cd apps/web && npm audit --omit=dev && npm audit)
(cd e2e && npm audit)
```

## Explorer review

Run the [source-only gates](development.md#run-checks-before-starting-interactive-servers) with an empty VITE_ARCGIS_API_KEY. The web script and Playwright server configuration enforce the empty value. Check the generated contract with `(cd apps/api && uv run --locked python -m ceii.contract) | cmp - docs/openapi.json`. Monitoring extraction tests use fabricated data. The API suite exercises the generated PostgreSQL test target. Playwright uses real probes and independently intercepts fictional science responses for error, version and attachment tests. An isolated installed SDK test loads the local layer without a basemap.

For real inputs run the [monitoring checks](../data/README.md#monitoring-archive) and all three inventory gates before [opening the combined preview](development.md#reopen-the-verified-explorer). Independently inspect page 2, both groups and blanks, AQS crosswalks, day counts and geography. Verify all five deep links, keyboard focus, repeated selection, both metrics, both sizes, download contents, disabled modes and recovery. Compare settled-font views at 1440×900, 1280×800, 390×844 and 375×812, then at 320 px and 200% reflow. Keep evidence in a fresh ignored directory. Use the [acceptance matrix](../reports/explorer.md) for expected values and the [provider procedure](explorer.md#optional-arcgis) for a separate authorized live check. Never record authenticated URLs or provider files.
