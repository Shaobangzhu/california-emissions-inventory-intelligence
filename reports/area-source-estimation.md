# Riverside area source estimation evidence

**December 22, 2026 · Local engineering PASS. Scientific benchmark reproduced at reviewed precision. Owner acceptance pending.** This record covers the [offline commands](../docs/development.md#offline-estimation). It authorizes no publication or deployment.

## Plain-language summary

Travel lifts loose road material into the air. More travel gives more opportunities for dust to become airborne. In this calculation Local roads have only 7% of travel but about 53% of modeled PM10 because their assumed surface silt loading is much higher. Heavier vehicles and more silt increase the estimated pounds per mile. More wet days reduce them. The estimated fine fraction comes from a common particle profile.

The displayed inputs give similar county totals under two methods, but some regions differ sharply from the printed estimates. The two MD regions have the same rounded traffic share and different printed emissions. Missing input precision could contribute. The cause cannot be determined from the printed tables. This work verifies arithmetic and reproducibility. It cannot establish actual emissions, exposure, compliance or an exact reconstruction of the agency inventory.

## Reproduction record

| Property | Evidence |
|---|---|
| Input | `bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a` |
| Run | `2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c` |
| Contract | prd-1, riverside-1, decimal50-even-1, September 2026 Section 7.9 |
| Files | 24/24 [registered](../data/manifest.json) local matches. Three pinned artifacts verified before and after migration |
| Database | Real PostgreSQL 18.7, dedicated loopback test role and database. Original eight table counts 3/1/3/1/4/4/16/4 in [schema order](../docs/database-schema.md). Sorted row digests unchanged |
| Results | Two baselines, 28 variants, 480 paired facts and 30 findings. Insert, identical replay and independent connection verification succeeded |

| Road | Table 5 factor | Equation factor | Table 5 PM10 | Equation PM10 | Table 5 PM2.5 | Equation PM2.5 |
|---|---:|---:|---:|---:|---:|---:|
| Freeway | 134.36 | 134.356723 | 817.446240 | 817.426303 | 122.652695 | 122.649703 |
| Major | 616.36 | 616.351199 | 2019.195360 | 2019.166528 | 302.967633 | 302.963307 |
| Collector | 616.36 | 616.351199 | 937.483560 | 937.470174 | 140.663544 | 140.661535 |
| Local | 5237.43 | 5237.336851 | 4289.455170 | 4289.378881 | 643.605916 | 643.594469 |
| County | — | — | 8063.580330 | 8063.441886 | 1209.889787 | 1209.869014 |

Factors are lb PM10 per million VMT. Mass columns are calculated US short tons/year. Published road-cell sums are 8031.92 and 1205.15, while printed regional totals sum to 8031.90 and 1205.14. The published Local PM10 share is 52.912255%. Calculations give 53.195417% and 53.195384%. Review the [method and extrapolation](../docs/emissions-methodology.md), [regional discrepancies and external intervals](../docs/scientific-validation.md) and [all sensitivity results](../docs/sensitivity-analysis.md).

## Local gates

Commands use the README environment. Successful final gates below exited 0. The initial sandbox blocked Docker access. The protected commands ran with local socket access after ownership verification. Interim lint and typing findings were corrected. No lock or application dependency changed.

| Directory | Command | Result |
|---|---|---|
| Root | `sh scripts/api-check.sh` | uv lock and sync with data, Ruff, format, strict mypy, one 0002_estimation head, current and drift checks, 116 pytest passes in 28.50 s |
| Root | `sh scripts/check-reversal.sh` | Fresh installs, repeated upgrade, rejected invalid states, predecessor fixture preservation, re-upgrade, full reversal, 116 repeat passes in 24.92 s |
| apps/api | `uv run --locked --group data python ../../research/acceptance.py` | Verified source and Q01–Q07 targets |
| apps/api | [Estimation CLI and independent acceptance](../docs/development.md#offline-estimation) | 64 masses, 16 factors, maximum relative factor error 4.06e-50. Q08–Q12 returned 1500/120/16/56/30 rows |
| Root | `sh scripts/web-check.sh` | Locked install, lint, types, 7 tests and build |
| e2e | `npm ci && npx playwright install chromium && npm run test:e2e` | 2 passes including real readiness |
| Root | `python3 research/worksheet.py --manifest`, `python3 -m unittest discover -s research` | 24 matches and 4 passes |
| Root | `.tools/review/bin/python research/worksheet.py`, `.tools/review/bin/python research/activity.py` | Historical arithmetic and separate activity evidence preserved |
| Root and app directories | `.tools/actionlint`, pip-audit on locked API/data/dev export, npm audit in both JS projects | Static validation passed. No known vulnerabilities reported in scanned dependencies |

129 distinct passes, zero failed or skipped. The earlier 99 comprise 86 API, 7 web, 2 browser and 4 research tests. The new 25 domain and CLI cases and 5 real database cases include all scenario families, corruption, concurrency, isolation and rollback. Repeat runs and independent scripts are excluded from the count. No remote CI or production checks were run.

## Owner review

Confirm the [schema and trace](../docs/database-schema.md#calculation-storage), original precision and the [SQL catalog](../docs/sql-analytics.md#estimation-reports). The LT/ED Major and total intervals remain disjoint. Preserve that evidence, assess the freeway extrapolation and seek higher-precision activity before any stronger claim. Review data rights and the future read contract separately. No mobile integration or inventory endpoint is included.
