# CEII Prompt 04 acceptance report

Local review record, December 22–23, 2026 UTC. Branch `feat/ceii-04-inventory-analytics-api`.

## 1. Executive Summary

**P0 local engineering verification — PASS.** A guarded read-only FastAPI preview serves the retained Riverside calculation through PostgreSQL 18. Ordinary startup leaves inventory disabled. The independent acceptance procedure used a real HTTP server and the retained research database.

**P1 local analysis — PASS. Mobile HTTP exposure — BLOCKED.** The original EMFAC export supports annual process analysis. Redistribution approval is unresolved. Mobile results remain in ignored local storage. No scientific acceptance, publication, deployment or remote CI result is claimed.

## 2. Scientific Objectives

Quantify how much modeled uncontrolled paved road dust is associated with each road class and basin/district pair. Compare agency display bases and two CEII reconstructions, test the influence of printed inputs and preserve regional disagreements. Separately examine exhaust and wear within the annual on-road model. Keep PM2.5 nested within PM10 throughout.

## 3. Implementation Summary

Fourteen new GETs under /api/v1 cover availability, metadata, four aggregation levels, comparison, factors, sensitivity, quality, methodology, sources and two attachments. The [contract and examples](../docs/api.md) include all limits and error states. No provider access, calculation submission or mutation route was added. Published data retains its source precision and identity. The [downloads](../docs/data-export.md) contain only 16 or fewer calculated road comparisons.

## 4. Architecture Decisions

The dedicated development command requires both dataset and run. A separate process verifies the registered archive, compares source tables, rebuilds the reviewed batch in memory and verifies stored facts in the guarded snapshot. Its scoped fingerprint is then fixed for the serving process. No latest-record selection occurs. Mismatched or incomplete initialization stops before serving.

The existing lifespan owns the async engine. Each selected request checks the fingerprint in the same repeatable-read, read-only transaction used for analytics. A client version precondition detects a changed pair across requests. PostgreSQL groups margins and ranks before projection. Q04–Q05 and Q09–Q12 are read as SQL resources without offline imports. Q13–Q14 extend the [catalog](../docs/sql-analytics.md#http-analytics). Existing tables and the estimation engine are unchanged. The separate mobile JSON contract avoids introducing a relational migration for an unapproved exposure path.

## 5. Verified Data Sources

- 24 of 24 registered local artifacts matched. [CARB Section 7.9](../data/manifest.json), September 2026, and the two pinned extracts supply the 2023 Riverside benchmark. Tables 2–8 supply inputs, Tables 10–11 the references and Table 13 an external check.
- Dataset `bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a` and run `2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c` matched the retained rows, the [previous report](area-source-estimation.md) and offline verification. The engine, contract and policy were prd-1, riverside-1 and decimal50-even-1.
- The [registered EMFAC2021 v1.0.2 file](../docs/mobile-source-analysis.md) passed metadata, unit, checksum, schema and coverage checks. Both archived Caltrans 2023 Table 6 versions supplied a separate travel comparison.
- Ordinary CI uses artificial input records, generated dataset identities and synthetic vehicle rows. Those fixtures supply no study findings.

## 6. Scientific Findings

County activity is 23,400 million vehicle-miles/year. Each mass below is a separate modeled or agency reference estimate in US short tons/year. Local percentages divide Local PM10 by county PM10 on the same basis.

| Basis | PM10 | PM2.5 | Local PM10 % |
|---|---:|---:|---:|
| Printed regional totals | 8031.90 | 1205.14 | No road margin |
| Published road cells | 8031.92 | 1205.15 | 52.912255 |
| CEII published_factor | 8063.580330 | 1209.889787 | 53.195417 |
| CEII engineering_equation | 8063.441886 | 1209.869014 | 53.195384 |

Local carries 7% of activity and ranks first for PM10. Its high proxy silt loading helps explain that contrast. Against printed totals, county published-factor PM10 is higher by 31.680330. In MD/MOJ it is lower by 14.634974% and in MD/SC higher by 19.770967%. Each denominator is the respective printed PM10 total. Cancellation obscures local differences.

In the independent on-road inventory the source TOTAL columns sum to 629.096964 PM10 and 254.556542 PM2.5 tons/year. Tire plus brake wear contributes 84.982003% and 64.953177% respectively of those totals. All 35 electricity rows report zero exhaust and together contribute 5.374307 and 1.534566 tons/year. See the [process, category and fuel results](../docs/mobile-source-analysis.md#verified-process-results).

## 7. Scientific Limitations

Rounded shares, missing planning inputs, proxy silt, freeway extrapolation below the AP-42 range, fleet weight and wet-day assumptions limit reconstruction. In the separate El Dorado LT/ED example, Table 13 Major prints 31.01 PM10 against 31.09635770 calculated from the displayed operands. Major and the sum remain unresolved under the reviewed interval test. No LT/ED mass contributes to Riverside.

Experiments describe model response. No inventory value establishes an observation, ambient concentration, exposure, compliance, time trend or statewide pattern. The EMFAC, Caltrans and CARB planning travel bases differ. No substitution, cross-inventory sum, technology effect or geographic allocation is supported. [Scientific validation](../docs/scientific-validation.md) retains the decision rules.

## 8. Files Created or Modified

| Status | Files | Purpose |
|---|---|---|
| Modified | README.md, docs/architecture.md, docs/qa.md, docs/sql-analytics.md | Local launch, roadmap, verification and SQL catalog |
| Modified | apps/api/src/ceii/main.py | Factory integration and version header CORS |
| Modified | apps/api/tests/conftest.py, apps/api/tests/test_estimation_db.py | Move the isolated source fixture for reuse without changing its behavior |
| Modified | scripts/api-check.sh, scripts/check-reversal.sh | Schema drift and production route checks |
| New | apps/api/src/ceii/api/ with __init__.py, routes.py, models.py, selection.py, analytics.py, q13.sql and exports.py | Request handling, validation, typed reports, snapshot checks, SQL and formatting |
| New | apps/api/src/ceii/attest.py, preview.py and contract.py in that package | Offline verification, guarded serving and schema generation |
| New | apps/api/tests/test_inventory_api.py, research/api_acceptance.py | Source-free integration suite and real HTTP acceptance |
| New | research/mobile.py, research/mobile_acceptance.py, research/test_mobile.py | Offline process analysis, independent reconciliation and synthetic tests |
| New | docs/api.md, docs/openapi.json, docs/inventory-analytics.md, docs/data-export.md, docs/mobile-source-analysis.md | Client contract, semantics, exports and mobile evidence |
| New | reports/inventory-analytics-api.md | This local acceptance record |

## 9. Dependency Changes

No dependencies or lockfiles changed. The Python, web and browser locks remain independent. The production application runs without the optional data group. The preview preflight uses that group in an isolated child. Mobile analysis and its validation use the Python standard library. No migration or additional service was required.

## 10. Commands Executed

Commands below use the README environment and the two IDs in section 5 as id and runid. The ordinary development database was never a migration target.

| Directory | Commands or procedure | Outcome |
|---|---|---|
| Root | `git status --short --branch`, `git branch --show-current`, `git remote -v`, `git log -5 --oneline --decorate`, `git diff --stat`, `git diff --check`, ancestor and main divergence checks | Clean starting tree, expected SSH origin, accepted merge at HEAD and main, 0/0 |
| Root | `docker compose config --quiet`, `docker compose ps -a`, filtered inspect of container and volume, port inspection, `docker compose start db`, `docker compose port db 5432`, read-only identity and version queries | ceii01, matching checkout, ceii01_pgdata, 127.0.0.1 port 55432, dedicated ceii_test login and database |
| apps/api | `uv lock --check`, `uv sync --locked --group data`, `.venv/bin/pytest --collect-only -q` before changes | Locked baseline and 116 collected |
| Root | `python3 research/worksheet.py --manifest`, `python3 -m unittest discover -s research`, `.tools/review/bin/python research/worksheet.py`, `.tools/review/bin/python research/activity.py` | Registry, tests, historical and travel checks passed |
| apps/api | Locked data-group commands below | Source, estimation and live HTTP acceptance passed |
| Root | `python3 research/mobile_acceptance.py`, `python3 research/mobile.py`, `sha256sum data/raw/mobile.csv` | Original verified and exclusive-create/replay checked |
| Root | `sh scripts/api-check.sh`, `sh scripts/check-reversal.sh`, `.tools/actionlint` | Final local gates passed |
| apps/api | `.venv/bin/python -m ceii.contract` with output compared using cmp | Reproducible offline schema |
| Root | `sh scripts/web-check.sh` | Lint, TypeScript, Vitest and production build passed |
| e2e | `npm ci`, `npx playwright install chromium`, `npm run test:e2e` | Chromium checks passed |
| Root | Preview launcher and curl sequences in [API guide](../docs/api.md#client-sequence) and [download guide](../docs/data-export.md), then Ctrl+C equivalent and `docker compose stop db` | Real loopback, expected invalid_request, 16 matching downloads, retained volume |
| Root and application directories | [Advisory commands](../docs/qa.md#inventory-http-gates) | No known vulnerabilities reported in the scanned sets |

Executed from apps/api with the identifiers set in the shell.

```sh
uv run --locked --group data python -m ceii.inventory verify --dataset "$id"
uv run --locked --group data python ../../research/acceptance.py
uv run --locked --group data python -m ceii.estimation verify --dataset "$id" --run "$runid"
uv run --locked --group data python ../../research/estimation_acceptance.py --dataset "$id" --run "$runid"
uv run --locked --group data python ../../research/api_acceptance.py --dataset "$id" --run "$runid"
```

## 11. Automated Test Results

| Suite | Accepted baseline | Final passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| API, domain and PostgreSQL | 116 | 128 | 0 | 0 |
| Web | 7 | 7 | 0 | 0 |
| Browser | 2 | 2 | 0 | 0 |
| Research | 4 | 8 | 0 | 0 |
| Distinct total | 129 | 145 | 0 | 0 |

Baseline counts come from the accepted Prompt 03 record with API collection and the original research suite rechecked. Reversal repeats and standalone acceptance scripts are excluded. The first 127-test run detected a source edition overwriting the response version and a test double failing to restore the original engine. Explicit source projection and direct restoration corrected both. A further empty-selection test brought pytest to 128.

## 12. Scientific Validation Results

The retained candidate matched all 30 executions, 480 paired cells and 30 findings. The prior independent script checked 64 baseline masses and 16 factors with maximum relative factor error about 4.06e-50. The [HTTP gate](../research/api_acceptance.py) bound a temporary loopback socket and queried facts through a separate guarded connection. It checked all eight county display targets and three Local percentages in section 6, 24 road rows, 32 regional rows and 64 calculated cell rows. All four roads and MD/MOJ, MD/SC, SC/SC and SS/SC were preserved. Each activity and mass margin matched independent sums. Ranks matched direct greater-than counts. Division error was below 1e-12 percentage points.

The first HTTP oracle lacked an independent published-cell lookup for cell comparisons. Adding a direct published_cell lookup fixed that verification defect. Final checks reconciled 180 comparisons including Q04, Q05 and all Q09 results, 16 factor pairs, 28 variants × two sizes against matching baseline sums, all Q12 findings and 16 CSV/JSON pairs in field order. See [the reviewed regional table](../docs/scientific-validation.md) and [scenario definitions](../docs/sensitivity-analysis.md).

Mobile validation checked both decomposition identities on 129 rows × two sizes at absolute error below 1e-10 tons/year each. Independent positional rational aggregation checked 116 groups × eight measures, percentages and stored replay. No independent field measurements were available.

## 13. Local Quality Gate Results

| Gate | Status | Evidence |
|---|---|---|
| Environment and dependencies | PASS | uv lock, locked sync, independent npm installs and advisory lookups |
| Static and contract checks | PASS | Ruff, format, strict mypy, actionlint, generated schema comparison |
| PostgreSQL | PASS | Real PostgreSQL 18 integration, one 0002_estimation head, current and no drift |
| Reversal and minimal runtime | PASS | Disposable project, predecessor comparison, down to base and restoration, repeated tests, 16 GETs and Pandas absent |
| Local scientific gates | PASS | Section 12 and registered source checks |
| Web and browser | PASS | Section 11, build and keyboard recovery with real readiness |
| Git hygiene | PASS | Whitespace, ignored material, untracked review and empty staged diff |
| Remote GitHub Actions | NOT RUN | Local checks only |

The final API run passed in 48.09 seconds and the disposable repeat passed in 43.46 seconds. The final Chromium run passed both tests in 3.9 seconds. After fixture cleanup the retained database contained one dataset, one calculation run, 480 calculated cells and 30 findings. Offline verification again matched the full candidate. The initially stopped database was returned to its stopped state. Reversal projects were stopped with their named volumes and ignored credentials retained according to the existing script. No original file or named volume was deleted.

## 14. Acceptance Criteria Results

| ID | Status | Evidence |
|---|---|---|
| A01 | PASS | Expected branch. HEAD, main and locally recorded origin/main at 1f84193307c97b545186753151349b2ac854737a. Ancestor test succeeded |
| A02 | PASS | Root AGENTS reviewed, no nested overrides, separate locks and existing factory retained |
| A03 | PASS | Health and readiness bodies, timeouts and browser recovery tests preserved |
| A04 | PASS | Fourteen versioned GETs plus two existing probes, explicit allowlist |
| A05 | PASS | Disabled default, explicit guarded preview and production rejection |
| A06 | PASS | Offline source and batch verification, scoped digest, version join and mismatch tests |
| A07 | PASS | Real PostgreSQL used with both synthetic and retained records |
| A08 | PASS | Eight county rows and annual activity independently checked |
| A09 | PASS | Twenty-four road rows across three bases and two sizes |
| A10 | PASS | Thirty-two regional rows covering four composite keys |
| A11 | PASS | Sixty-four baseline cell rows plus selected variant filtering |
| A12 | PASS | Two agency bases and two CEII paths, compatible grain restrictions |
| A13 | PASS | All section 6 county values matched the specified display precision |
| A14 | PASS | Direct sums and Q03/Q08 activity and mass margins agreed |
| A15 | PASS | Full-denominator percentages, gaps, ranks and three Local values verified |
| A16 | PASS | Q11 and independent stored-cell sums matched 56 responses |
| A17 | PASS | Sixteen Q10 factor pairs and synthetic zero factor checked |
| A18 | PASS | All 30 scoped Q12 findings, evidence and units matched |
| A19 | PASS | Opposing MD residuals and both unresolved T13 findings retained |
| A20 | PASS | Methodology and three linked artifacts with safe method URL |
| A21 | PASS | NUMERIC, Decimal strings, explicit units and division checks |
| A22 | PASS | Unknown, repeated, conflicting and inapplicable inputs rejected |
| A23 | PASS | Empty selection, disabled status, missing records and unavailable database covered |
| A24 | PASS | Multiple versions, swapped selection, altered evidence and 409 checks |
| A25 | PASS | Ordered UTF-8 CSV and text protection tested |
| A26 | PASS | Ordered typed JSON and repeat-byte checks |
| A27 | PASS | All 16 matching records including field order, values and identifiers |
| A28 | PASS | Registered EMFAC hash, 68 columns, 129 pairs, 52 categories, units and coverage reviewed |
| A29 | PASS | Conditional P1 analysis implemented locally, including category, fuel and wear partitions |
| A30 | PASS | Conditional P1 process checks and independent rational reconciliation passed |
| A31 | PASS | Locked no-dev install started without Pandas or provider files |
| A32 | PASS | Transaction read-only setting checked, no-row DELETE rejected, retained counts preserved |
| A33 | PASS | Sanitized failures, CORS restrictions, Host checks, timeouts and recovery |
| A34 | PASS | 128 pytest passes with a real PostgreSQL service |
| A35 | PASS | Existing source and estimation gates, worksheet, activity and eight research tests |
| A36 | PASS | Seven frontend and two browser tests, build and static checks passed |
| A37 | PASS | One reviewed head, no drift, disposable reversal, restoration and predecessor preservation |
| A38 | PASS | pip-audit and both npm projects scanned within the scope of section 15 |
| A39 | PASS | Offline OpenAPI, drift comparison and five-view integration guide |
| A40 | PASS | Runbooks, SQL notes and this 20-section record |
| A41 | PASS | Only data/README.md and data/manifest.json tracked under data. Ignored materials verified |
| A42 | PASS | Read-only Git inspection, local changes unstaged, no remote repository or provider writes |
| A43 | PASS | No provisioning, deployment or paid resource use |
| A44 | PASS | Scientific, rights, runtime and geographical limitations documented |
| A45 | PASS | Prompt 05 engineering entry and outstanding prerequisites assessed in section 20 |

## 15. Security and Deployment Considerations

The selected API checks local host, configured browser origins, generated test target, active role, PostgreSQL version, revision, candidate and content. Requests use bound inputs, fixed SQL and transaction-local limits. The test owner has broader privileges than a deployment role. No dedicated production role was provisioned or tested. [Minimum permissions](../docs/api.md#operating-boundaries) and a separately authorized release selection remain deployment prerequisites.

The advisory review covered the hashed API lock export with development and data groups, web runtime and full web tree, and browser dependencies. It excludes operating system packages, PostgreSQL image contents and the standalone inspection environment. A clean advisory lookup is time-specific. No production security certification is implied. AWS Lightsail with Docker Compose and legacy configuration retirement belong to Prompt 06.

## 16. Known Issues

- **Implementation** — No outstanding failure in the exercised P0 contract. Full scoped hashing is appropriate for the small pilot. Review cost, serialization settings and immutable release projections before scaling. No public release mode is enabled.
- **Environment** — The restricted shell could not reach Docker and a sandboxed TestClient attempt stalled. The isolated stalled process was terminated. Local socket access and loopback tests succeeded outside that sandbox. An initial browser run warned about conflicting terminal color variables. The final run unset NO_COLOR. No remote CI was executed.
- **Science and rights** — Upstream precision, LT/ED, activity compatibility, subcounty boundaries and redistribution approval remain open. The P1 local gate passed. Mobile HTTP and public distribution remain blocked.

## 17. Manual Verification Instructions

Use the repository root and separate terminals. For this existing installation first inspect the stopped or running service. Never regenerate credentials. On another installation follow [fresh setup](../docs/development.md#fresh-development-setup) and the prior offline gates first.

```sh
export PATH="$PWD/.tools:$PATH" UV_CACHE_DIR="$PWD/.cache/uv" UV_PYTHON_INSTALL_DIR="$PWD/.tools/python"
docker compose config --quiet
docker compose ps -a
docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}} {{.Config.Image}} {{range .Mounts}}{{.Name}}{{end}}' ceii01-db-1
ss -ltn | grep -E ':(8000|55432)\b' || true
```

Confirm this directory, postgres:18-bookworm, ceii01_pgdata and no conflicts. If this verified service is stopped, run `docker compose start db`. Wait for readiness. Check the generated port, expected here as 127.0.0.1:55432, and expect ceii_test twice with 0002_estimation. In terminal A start the ordinary backend.

```sh
docker compose port db 5432
docker compose exec -T db psql -U ceii_test -d ceii_test -Atc 'SELECT current_database(),current_user; SELECT version_num FROM alembic_version'
(cd apps/api && uv run --locked uvicorn ceii.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log)
```

In terminal B check live, ready, disabled with publication_authorized false and a 503 inventory_disabled. Readiness requires the configured ordinary application database.

```sh
base=http://127.0.0.1:8000
inv=$base/api/v1/inventory
curl -i "$base/health"
curl -i "$base/ready"
curl -i "$inv/status"
curl -i "$inv/summary"
```

Stop the ordinary backend with Ctrl+C in A. Run both prior real-file acceptance scripts in section 10 on the verified local installation. Enable preview only through the following command in A.

```sh
id=bc71193522fc83b96055aa70585879119c3d6cc0a2161b43cc1a70ad0c13d11a
runid=2cdd11ba32e19e8ca7c37364cbda5c415d5d842997d586d112cc8c73c3bec01c
(cd apps/api && uv run --locked --group data python -m ceii.preview --dataset "$id" --run "$runid")
```

In B confirm local_preview and publication_authorized false, then examine the following responses. Expect section 6 values, opposite MD residuals, an engineering minus published-factor comparison, 56 responses, 30 findings and the separate LT/ED issue. Both invalid requests should return 422. Mobile summary should return 404.

```sh
curl -fsS "$inv/status"
version=$(curl -fsS "$inv/status" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')
for endpoint in metadata summary roads regions cells comparisons factors sensitivity quality methodology sources
do
  curl -fsS -H "Inventory-Version: $version" "$inv/$endpoint"
done
curl -fsS "$inv/comparisons?basis=published_factor&pollutant=PM10"
curl -fsS "$inv/comparisons?grain=region&basin=MD&basis=printed%20totals"
curl -i "$inv/summary?pollutant=NOx"
curl -i "$inv/roads?road=Major&road=Local"
curl -i "$base/api/v1/mobile/summary"
python3 research/mobile_acceptance.py
```

Run the [download and comparison block](../docs/data-export.md) in B with the same base and version. Expect 16 matching road records. Mobile acceptance should print 116 groups when the registered file is present. For the full independent HTTP gate stop the interactive server with Ctrl+C in A and run the following in A.

```sh
(cd apps/api && uv run --locked --group data python ../../research/api_acceptance.py --dataset "$id" --run "$runid")
```

Expect the section 12 counts and automatic server shutdown. If you started the verified database and no other work depends on it, use `docker compose stop db` and `docker compose ps -a`. Preserve the named volume and all generated credentials.

## 18. Recommended Git Commit

`feat(api): serve pinned Riverside inventory analytics and verify EMFAC processes offline`

## 19. Pull Request Information

**Title** — Add a versioned Riverside inventory API and local EMFAC particulate analysis

### Summary

- Add a disabled-by-default read API with an explicit verified preview, version checks, PostgreSQL margins, baseline comparisons, factors, sensitivity, QA and provenance.
- Deliver deterministic road exports, a generated OpenAPI contract and guidance for dashboard integration.
- Validate the registered EMFAC export offline with a separate local representation and independent process reconciliation.

### Validation

- 128 pytest, 7 web, 2 browser and 8 research tests passed locally. Real PostgreSQL integration, disposable reversal and production dependency isolation passed.
- Reconciled the retained candidate over loopback HTTP against direct facts, existing SQL and reviewed targets. Verified 56 sensitivity responses, 30 findings and 16 matching export pairs.
- Checked 129 EMFAC rows and all 116 aggregate groups. Dependency scans reported no known advisories within scope. Remote CI has not been run.

### Review and release

Review the acceptance evidence in `reports/inventory-analytics-api.md`, scientific distinctions, version contract and exposure restrictions. No database migration, lockfile change, frontend implementation or deployment is included. Rights and scientific review remain open. Keep mobile artifacts and source files local.

## 20. Recommended Next Milestone

Prompt 05 can begin local client integration after owner review of the API and milestone. Use the [view mapping](../docs/api.md#prompt-05-integration), maintain one inventory version per view and design disabled, conflict, zero-reference and unavailable states. Verify county geometry, projection, vintage and display rights independently before using ArcGIS. Basin/district pairs carry no verified polygons. Defer mobile views and any public launch pending separate approvals. No Prompt 05 implementation was started.
