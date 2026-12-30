# CEII 05 · Explorer acceptance record

23 December 2026 · Riverside County, California · 2023 · private research preview

**Ready for local engineering review.** The five views work with the retained PostgreSQL inventory and independently verified station snapshot. A05–A09 passed. The live developer basemap worked. A10 remains blocked on account-side restriction evidence. Scientific acceptance, data redistribution, owner acceptance and release authorization are pending. No remote CI run or deployment is claimed.

[Reopen the verified explorer](../docs/development.md#reopen-the-verified-explorer) for the shortest startup path. [Fresh setup](../docs/development.md#fresh-development-setup) also works without provider files, with both selections disabled. See [view definitions and troubleshooting](../docs/explorer.md) and [monitoring acquisition](../data/README.md#monitoring-archive).

## Purpose and implementation

The review asks where the reported concentrations were higher, why a small travel share can produce a large modeled mass share and how a small county discrepancy can hide regional differences. Site observations cannot identify a road contribution. The two datasets have different coverage, units, version checks and access decisions.

| View | Delivered behavior |
|---|---|
| Overview | Linked locator, ranking and detail, relative colors, missing-site key, two sizes and two periods, optional ArcGIS, independent link to the emissions question |
| Road dust | Paired shares, selected road, county total, four series at applicable grains and on-demand basin/district, cell, factor and comparison details |
| How it works | Published-factor PM10 example and paired engineering-equation experiments using precomputed responses |
| Data checks | Signed comparisons centered at zero, precise reference bases, classifications, rounding limits and external example |
| Sources | Named official links, measurement qualifications, coverage, lineage, review limits and guarded CSV/JSON actions |

A six-site immutable projection avoids a new migration and a second database. Replacement requires offline validation, a new reviewed pin and restart. A subprocess checks every original and the artifact before selection. HTTP uses bounded in-memory observations and the existing read-only inventory queries. No station data enter SQL or the web build. No handler reads provider files. The ordinary factory selects neither dataset.

React Router preserves deep links. Strict schemas check status, identity and row scope. Readers serialize dependent inventory calls, share concurrent duplicate reads, abort superseded requests and restart once on conflict. Downloads validate the attachment and original records against the selected filters before saving. See [API](../docs/api.md), [architecture](../docs/architecture.md) and [export contract](../docs/data-export.md).

## Evidence and scientific limits

The [monitoring register](../data/monitoring.json) identifies nine independently hashed files. The projection also uses the previously registered Census archive. The [field review](../data/README.md#fields-and-qualifications) documents sources, units, dates and crosswalks. The reviewed snapshot is `a7cbbea6bde50f25060fa71c5cce61d044de40e6f43361dec1fbcf2873b4939e`. Initial acquisition used public official GETs. The acquisition command subsequently verified those existing originals. Validation rejected an unreviewed digest before the pin was established.

- Visual inspection of South Coast AQMD page 2 and two positional extractions agreed on all eight Riverside rows. Two have both groups blank. Six sites report PM10 and three report PM2.5. All nine reported groups matched for day count, annual mean and 24-hour maximum including published precision. Three missing fine groups remain unreported. Notes g and i qualify methods and exclusions. No threshold was reapplied. No change to the proposed ranking was warranted.
- Annual ranges were 20.8–44.0 for PM10 and 5.86–11.60 for PM2.5. Peak ranges were 100–306 and 26.2–53.9 µg/m³ respectively. Coverage spans 58–362 and 112–364 days. Mecca led both PM10 rankings and Mira Loma both PM2.5 rankings. Lake Elsinore rose from sixth by PM10 mean to second by peak. Sparse coverage and differing peak dates limit comparisons. These are selected historical site summaries only.
- CARB and district records matched the six AQS identities. EPA 2023 annual coordinates and dated site records resolved vintage, including the earlier Palm Springs fire station. Secondary coordinates differed by less than 0.0002° per axis. The locator retains true positions and approximates NAD83 and WGS84 as coincident at county scale. The 2023 TIGER/Line 06065 polygon passed validity and containment checks before and after reduction to 152 positions. Hausdorff distance was approximately 0.000982° within the 0.001° tolerance.
- The unchanged September 2026 CARB Section 7.9 benchmark and calculation pins are in the [restart commands](../docs/development.md#reopen-the-verified-explorer). Both loads returned identical replay. The independent run reconciled these county values in US short tons/year.

| Basis | PM10 | PM2.5 |
|---|---:|---:|
| Printed regional totals | 8031.90 | 1205.14 |
| Displayed road cells | 8031.92 | 1205.15 |
| CEII published_factor | 8063.580330 | 1209.889787 |
| CEII engineering_equation | 8063.441886 | 1209.869014 |

Count 23,400 million annual vehicle-miles once. Local roads account for 1,638 million (7%). The common published PM10 factor yields 1,638 × 5,237.43 ÷ 2,000 = 4,289.455170 short tons/year, or 53.195417% of the published-factor county mass. The gap is +46.195417 percentage points. Higher assumed silt loading helps explain the modeled difference. PM2.5 is nested within PM10.

Published factors versus printed totals give +0.394431% PM10 and +0.394127% PM2.5 countywide. The PM10 MD/MOJ and MD/SC residuals of −14.634974% and +19.770967% partly cancel. Both have 2% displayed travel shares. Recover more precise allocation inputs before interpreting the cause. Only displayed cells versus printed totals qualify for the 0.025 regional and 0.100 county rounding bounds. The county differences of +0.02 and +0.01 fit. The separate El Dorado Table 13 Major product of 31.09635770 versus 31.01 remains unresolved. Seek original intermediate values or an agency correction. See [validation](../docs/scientific-validation.md).

In the browser the PM10 engineering-equation minus/plus pairs gave S01 travel −10.00%/+10.00%, S02 weight −10.19%/+10.21%, S03_local silt −4.86%/+4.82% and S04 wet days +0.70%/−0.70%. S04 changes ten days in either direction. The other three inputs change by 10%. These are one-input sensitivity results. The independent gate checked all 28 path/variant pairs across two sizes, including zero responses. See [sensitivity analysis](../docs/sensitivity-analysis.md).

## Local verification

Ubuntu · Node 22.23.4 · npm 10.9.9 · uv 0.14.0 · Python 3.12.16 · PostgreSQL 18. The verified generated test role and database were both ceii_test at 127.0.0.1:55432. The retained container belonged to this checkout and was stopped initially. Baseline checks passed with 128 API tests, seven web tests, a production build and the existing real inventory gate.

Each final gate below exited 0. Server checks refer to successful probes and controlled shutdown. The private evidence directory (denoted by `$ev`) is `.cache/ceii-05-evidence/run1/`. No automated test was skipped.

| Command or linked command sequence | Result and evidence |
|---|---|
| `(cd .cache/ceii-05 && sha256sum -c SHA256SUMS)` | Five matches. Both installed vectors match byte for byte. Offline HTML review and PNG comparison completed. |
| `python3 research/worksheet.py --manifest` and `python3 -m unittest discover -s research` | 24 registered matches in this checkout and 11 tests. Real availability checked separately. |
| `docker compose config --quiet` and `sh scripts/api-check.sh` | Locked sync, Ruff, format on 42 files, mypy on 38, sole head 0002_estimation, upgrade and drift checks clean. 143 passed, including 15 monitoring cases. Real PostgreSQL with synthetic inputs. See `api-check`. |
| `(cd apps/api && uv run --locked python -m ceii.contract) \| cmp - docs/openapi.json` | Exact generated contract. 18 GET routes including two probes and two exports. |
| `sh scripts/check-reversal.sh` | Separate generated rehearsal under `.cache/reversal.lsHrOzoO`. Predecessor preservation, upgrade, ordinary startup without the data group and another 143 passes. No downgrade of retained data. See `reversal`. |
| `VITE_ARCGIS_API_KEY='' sh scripts/web-check.sh` | Clean npm install, lint, strict type check, 16 tests in three files and production build. See `web-handoff`. |
| `(cd e2e && npm ci && npx playwright install chromium && VITE_ARCGIS_API_KEY='' npm run test:e2e)` | Seven passed with zero retries. Real probes and PostgreSQL. Fictional HTTP for science edge cases, attachments and controlled mobile 503. Real local SDK layer, no tiles. See `e2e-handoff`. |
| [Inventory](../docs/development.md#offline-riverside-benchmark) and [estimation](../docs/development.md#offline-estimation) | Locked data group, inspect, validate, verify and local replay. `research/acceptance.py` matched transcription and SQL. `research/estimation_acceptance.py --dataset "$id" --run "$runid"` verified 64 masses and 16 factors, maximum relative error 4.06 × 10⁻⁵⁰. See `real`. |
| [Inventory-only preview and API acceptance](../docs/development.md#local-inventory-api) | `research/api_acceptance.py --dataset "$id" --run "$runid"` verified 8 county, 24 road, 32 regional, 64 cell rows, 180 comparisons, 16 factors, 56 responses, 30 findings and 16 export pairs. Separate activity and mobile checks passed, including 116 mobile groups outside the UI. |
| [Monitoring commands](../data/README.md#monitoring-archive) | `.tools/review/bin/python research/monitoring.py` with acquire, validate, build twice and verify. `.tools/review/bin/python research/monitoring_acceptance.py` independently reconciled the PDF, sites and rankings. |
| [Combined launcher and keyless production preview](../docs/development.md#reopen-the-verified-explorer) | Real browser matrix and downloads. A separate TestClient run checked inventory-only, monitoring-only, combined and disabled modes against real pins and readiness. See `modes`, `report-handoff` and `zoom-handoff`. |
| Web `npm audit --omit=dev` and `npm audit`, E2E `npm audit` | No known advisories in the tested locks. |
| API `uv export --locked --group data --no-emit-project --format requirements-txt` then `uv tool run pip-audit --require-hashes -r "$ev/requirements.txt"` | Export saved privately to the named evidence directory. No known vulnerabilities reported. See `python-audit`. |
| `git diff --check`, `git status --short --branch` and untracked review | Unstaged handoff. No staged changes, source archives, private credentials or screenshots in deliverables. |

## Browser and visual review

Chrome for Testing 161.0.8219.4 via Playwright. The private reference ran with external access blocked. Reviewed all five views with fonts settled at 1440×900, 1280×800, 390×844 and 375×812. Also checked 320×720, 720×450 at device scale 2 for equivalent desktop 200% reflow and doubled root text at 390 and 320 px. No page-wide overflow. Zoom was simulated. Other browser engines and human screen-reader review remain open.

- Inspect `pair-{width}-{0..4}.png` in route order, reference left and implementation right. Use `ref-*` and `app-*` for full pages. Compare `peak`, `fine`, `fineavg` and `extent` suffixes. Inspect `app-390-error.png`, `app-1440-nokey.png`, `app-1440-roadfine.png`, `app-1440-checkfine.png` and `zoom-*` privately.
- The approved lockup, navigation, headline hierarchy, paired charts and layout match the reference structure. The locator omits unverified roads, lakes and background labels. Ordered greens replace risk-like colors. West-side labels use leaders and compact value targets at small widths. Mobile detail comes before ranking. Conditional headlines, coverage, service details and controlled downloads add text and height. Sources shows a selected site when entered through Site info.
- Final combined preview recorded 192 subsequent version-guarded science GETs, no unguarded reads, page errors, external traffic or initial SDK fetch. Monitoring 503s were deliberately injected at two widths. Other scientific responses came from the selected API. Both Local PM2.5 engineering-equation attachments retained the requested fields and text GEOID. Nineteen axe scans passed across default, expanded, selection and mobile states. Keyboard and focus checks included navigation, marker, ranking, disclosures and retry.
- Corrections included the Method heading level, repeated region labels, download status after filter changes, and an intercepted attachment missing the production exposed header. Local SDK workers initially underwent Vite transforms. Serving packaged assets unchanged fixed initialization. A style subrequest initially returned 401. Scoping the key to basemap styles fixed that request. Final checks retained the original assertions and build warnings.
- A separate private development harness exercised the installed SDK with six real sites and no remote basemap. Selection by Banning hit and ranking, metric and size changes, reset, route return and forced WebGL loss worked. The locator recovered all six sites. Repeated mounting and cleanup showed no accumulating views in these checks. This was a functional lifecycle check, without a long-duration heap profile. `sdk.png` is from the offline run only.
- A separate authorized developer run at http://127.0.0.1:5173/ loaded Light Gray twice on demand, with 16 successful tile responses, working feature selection and visible credits including Esri, Garmin, USGS, EPA and FAO. The final run had no observed provider HTTP or page errors. No live tile files, signed request traces or keyed screenshots were saved. Success at this referrer cannot establish the portal allowlist or privilege scope. Port 4173 was deliberately keyless.

## Files, dependencies and operating boundaries

- Web changes cover `apps/web/{index.html,package.json,package-lock.json,vite.config.ts,.env.example}`, `src/{App,main,Service,Overview,MapPanel,Inventory,Sources,ui}.tsx`, `src/{api,contracts,data,ranking,arc}.ts`, CSS, two approved SVGs and App, explorer and inventory tests. The pre-existing developer placeholder is preserved as a commented example next to the blank optional key. The root example points to the web directory. Private environments are unchanged.
- API changes cover `apps/api/src/ceii/{main,preview,contract,monitor_archive,api/monitoring}.py`, inventory and monitoring tests and `docs/openapi.json`. Source work covers `data/monitoring.json` and `research/{monitoring,monitoring_acceptance,test_monitoring}.py`. No inventory computation, migration, head guard or API lock change.
- Other changes cover `scripts/web-check.sh`, Playwright config, service and explorer specs, fictional fixtures, root and data READMEs, architecture, API, QA, export and explorer guides and this report.
- Only the web lock changed. Runtime additions are @arcgis/core 5.2.13, react-router 7.18.8, zod 4.6.7, Fontsource variable DM Sans 5.3.1 and Fraunces 5.3.2. Development entries include @types/node 22.20.8 and Prettier 3.10.3. E2E retains its independent lock. Runtime review found MIT router and validation code, OFL-1.1 fonts, Esri MLA components and transitive amCharts and marker.js linkware terms. Development licenses include MIT, Apache-2.0 and MPL-2.0. The build includes the SDK and both font notices. Review redistribution obligations and service usage separately before any release.
- Final minified entry 398.60 kB (124.80 gzip), deferred ArcGIS module 1,604.29 kB (461.44 gzip). UnitFactory 576.95, MultiPathImpl 589.17 and VideoLayer 731.85 kB also exceed the 500 kB warning threshold. The output occupies about 105 MiB including 88 MiB of static SDK assets. Retain deferred loading and profile on target hardware before setting a release budget. No threshold increase.
- Exact local origins, Host checks, no-store, attachment names, route allowlist and generated target guards remain in force. No deployment, provider uploads, credential provisioning, private environment edits or owner Git actions. Scientific verification conveys no publication rights. Resolve district, agency, mapping and third-party licensing with the owner before distribution.

## Acceptance matrix

| ID | Result | Implementation, check and local evidence |
|---|---|---|
| A01 | PASS | Expected repository, branch `feat/ceii-05-dashboard-arcgis` and matching origin upstream. HEAD and origin/main both `9ed7e5b7cac91408d12a77e227f3943bdb47a49b`, ancestry true, divergence 0/0. Owner example preserved. All five pack hashes match. |
| A02 | PASS | App, CSS and byte-identical logo and favicon. PNG and offline interactive reference reviewed against paired desktop and phone captures. |
| A03 | PASS | App and Service. Five direct routes, history, keyboard, independent live/ready and mobile recovery in both browser specs. |
| A04 | PASS | API reader, runtime schemas and cancellation tests. Real inventory acceptance, version headers in `report-handoff`, conflict and stale attachment tests. |
| A05 | PASS | Monitoring register, two extractions and six crosswalks. Offline build replay and independent acceptance confirmed vintage, blanks, qualifications and containment. |
| A06 | PASS | Preview, archive guard and two monitoring reads. API tamper, origin, version and shape tests plus four actual selection modes in `modes`. |
| A07 | PASS | Overview and ranking. Real mean and peak captures for both sizes, selection, coverage, hollow markers and independent ranks. |
| A08 | PASS | MapPanel and keyboard list. Keyless, failed initialization, retry, error and lost-context recovery exercised. |
| A09 | PASS | Deferred MapView and client FeatureLayer. Installed SDK browser test, offline real layer, feature hit, reset and repeated lifecycle. |
| A10 | BLOCKED | Live developer rendering and attribution passed on 5173. Account-side allowed referrers and privilege restrictions require owner inspection. See recovery below. |
| A11 | PASS | RoadChart and drill-down. All four county series and applicable road, region, cell and factor rows reconciled in `real`. |
| A12 | PASS | Method example, paired experiment controls, component tests and 56 independently checked responses. |
| A13 | PASS | Checks, regional signs, 30 findings, rounding limits and unresolved external example verified against the API. |
| A14 | PASS | Sources and attachment validation. Real filtered CSV/JSON, 16 paired export records and synthetic rejection tests. |
| A15 | PASS | Local Chromium matrix, 19 clean real-preview axe checks, keyboard review, private comparison and zoom captures, measured build. |
| A16 | PASS | Real PostgreSQL, isolated reversal, unchanged dust identities, local CI-equivalent suites, package audits and ordinary startup. |
| A17 | PASS | Combined production-build preview exercised. Restart procedure and walkthrough below, including unresolved checks. |
| A18 | PASS | Read-only Git inspection, ignored archive and evidence checks, keyless output and protected target. Services stopped, volumes retained. |

## Owner walkthrough and open decisions

1. In VS Code Remote SSH open this checkout. Use the two root terminals in [Reopen the verified explorer](../docs/development.md#reopen-the-verified-explorer). Keep forwarded ports 8000 and 4173 private. Do not forward PostgreSQL. Check http://127.0.0.1:8000/ready and open http://127.0.0.1:4173/. Ordinary startup shows disabled data even with ready probes.
2. Check six PM10 bars, Mecca leading at 44.0 µg/m³ and Lake Elsinore moving to second on Highest day. Select from the list and map, switch to Full county, zoom and reset. Choose PM2.5 and check three reported sites, three missing sites and Mira Loma leading. Compare both statistics and coverage.
3. Open Road dust and return to PM10. Check 7% versus 53%, select a road and inspect both basin and district. In How it works compare the Local calculation with the separate county wet-day response. In Data checks inspect opposite MD signs and the separate El Dorado exception. In Sources inspect that both versions are private and compare filtered CSV and JSON locally.
4. To resolve A10 the account owner should inspect the existing developer credential's allowed referrers and Basemaps-only privilege using the [ArcGIS procedure](../docs/explorer.md#optional-arcgis). Verify the exact host and authorized ports, expiry and service allowance. If 4173 is authorized for a keyed test, rebuild privately and verify attribution there, then restore a keyless build. Record only the restriction decision. Keep credentials and network traces private.
5. Stop the two processes with Ctrl+C. After confirming ownership, use `docker compose stop db` only if started for the review. Preserve the volume. These services are stopped at handoff. For an archive mismatch restore matching originals separately and rerun the linked validation sequence. Preserve changed editions for review.

Owner scientific review should address sparse sampling, attribution limits, allocation precision, local silt proxies, the external discrepancy and redistribution permissions. Human accessibility and browser coverage beyond Chromium remain owner review items.

## Suggested owner Git text

**Commit**

```text
feat(web): build the CEII explorer with ArcGIS monitoring and road dust analytics
```

**PR title**

```text
CEII 05 — Explore Riverside air monitoring and paved road dust with ArcGIS
```

**PR summary**
Add a five-view research explorer, independent monitoring selection, local and optional ArcGIS maps, inventory comparisons, sensitivity controls and controlled downloads. Keep the default service unselected.

**Validation**
Local PostgreSQL and reversal, 143 API tests, 11 research tests, 16 web tests, seven browser tests, production build, independent scientific checks and private visual comparison passed. Inspect the desktop and phone pairs, peak, fine, error and no-key captures privately. Leave them out of the PR. Account restriction evidence, scientific sign-off and publication rights remain open.

After owner acceptance, consider Prompt 06 for AWS Lightsail and Docker Compose deployment planning, validation and recovery rehearsal under separate authorization.
