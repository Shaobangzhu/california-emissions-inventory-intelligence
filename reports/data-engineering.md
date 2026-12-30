# Riverside candidate evidence • 2026-12-22 UTC

**Local engineering PASS.** Owner scientific acceptance and publication remain pending. The tested release candidate is a transcription benchmark. No public endpoints changed. No release, deployment or remote CI run was performed.

## Evidence chain

The [registry](../data/manifest.json) matched 24 of 24 archived files. The CARB September 2026 Section 7.9 PDF (672387 bytes), pilot CSV (1835) and context JSON (1043) passed complete record pins, signature, length and SHA-256 checks. An isolated extraction from the verified PDF reproduced both derivative digests. The original and processed files were preserved. Use the [runbook](../docs/development.md#offline-riverside-benchmark) to inspect all digests.

The protected ceii01 test service returned PostgreSQL 18.7, ceii_test as database and login, on loopback port 55432. One head `0001_riverside` introduced eight domain relations and 28 checks. Repeated upgrade and Alembic metadata comparison passed. In a fresh source-only Compose project the sequence was zero domain tables, eight, zero after reversal, then eight on re-upgrade. API lifespan also succeeded without Pandas or scientific files.

Retained version `bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a` loaded at 18:33:49 UTC. One version links three source records via three role rows. One county, four roads, four regions, 16 cells and four evidence records persisted. This represents 16 factors, 32 particle-specific values and eight printed totals. Fresh comparisons passed after insertion and identical replay. A synthetic concurrent pair produced one insert and one replay. Injected failure after all facts rolled back the candidate, including its new source. The prior version remained unchanged. An initial test cleanup error attempted parent removal too early. Set-based removal of the run's synthetic sources fixed it. The retained database was rechecked for a single real version.

## Published benchmark

All seven [SQL reports](../docs/sql-analytics.md) were checked against Python. Q01 matched provenance and Q02 found zero key exceptions. Q03 conserved both share sums of 1.00, 16 allocations and all road and regional margins. Total travel was 23400 million vehicle-miles/year, including 243.36 for MD/MOJ Freeway.

| Q04–Q06 | Cells | Printed regions | Signed | Absolute | Relative to printed | Local share of cells |
|---|---:|---:|---:|---:|---:|---:|
| PM10 | 8031.92 | 8031.90 | +0.02 | 0.02 | +0.000249% | 52.912255% |
| PM2.5 | 1205.15 | 1205.14 | +0.01 | 0.01 | +0.000830% | 52.912086% |

Mass is in US short tons/year. Q07 found three +0.01 residuals at MD/SC and SS/SC for PM10 and SC/SC for PM2.5. Each is within the conditional 0.025 display bound. No integrity failures were found. Upstream precision is unavailable. The external El Dorado Table 13 Major calculation gives 31.09635770 against 31.01 with disjoint rounding intervals. Keep both. The earlier Table 5 Local share of 53.20% uses recomputed mass. See the [feasibility review](../research/scientific-data-feasibility.md) for the separate paths.

The verified 2023 Census TIGER/Line archive contained one valid nonempty Riverside NAD83 polygon. Both Caltrans 2023 Table 6 versions gave 58196.87 thousand DVMT, annualized to 21241.85755 million VMT (−9.222831% against Section 7.9). The 129 EMFAC2021 v1.0.2 annual rows gave 19906.683419 million VMT (−14.928703%). Neither source replaces the planning activity. Redistribution rights, exact reconstruction, current silt representativeness and subcounty attribution remain open.

## Quality gates

| Working directory and command | Exit | Result |
|---|---:|---|
| Root, `sh scripts/api-check.sh` | 0 | Locked data group, Ruff, format, strict mypy, migration and drift checks, 86 pytest passes including 9 new PostgreSQL cases |
| Root, `sh scripts/check-reversal.sh` | 0 | Separate generated credentials, port and volume. Clean installation and same 86 passes after reversal |
| Root, `sh scripts/web-check.sh` | 0 | Locked install, lint, typecheck, seven passes and build |
| e2e, `npm ci && npx playwright install chromium && npm run test:e2e` | 0 | Two passes with real readiness and controlled keyboard recovery |
| Root, `python3 research/worksheet.py --manifest`, `python3 -m unittest discover -s research` | 0 | Registry and four research passes |
| Root, `.tools/review/bin/python research/worksheet.py` and `.tools/review/bin/python research/activity.py` | 0 | Real published references, independent historical calculations, GIS and transport evidence |
| apps/api, `uv run --locked --group data python ../../research/acceptance.py` | 0 | All reviewed targets matched |
| Root, `.tools/actionlint` | 0 | Static workflow validation only |

The 99 distinct automated tests passed without failures or skips. Repetitions and separate real-source gates are excluded. npm audit and pip-audit on exported locked API, development and data requirements reported no known vulnerabilities. The review environment and container OS were outside this scan. Next steps require owner review of the benchmark, rounding policy and unresolved inputs before estimation.
