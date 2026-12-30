# Native SQL catalog

Use the shell function and dataset variable from the [runbook](development.md#offline-riverside-benchmark). The Python runner binds `:dataset` and selects only the [seven packaged files](../apps/api/src/ceii/inventory/sql). A dataset determines one year and county. Unknown versions and names fail. Q03–Q06 require an empty Q02 before returning calculations. Each command runs in one read-only snapshot. Mass always means published uncontrolled primary PM in US short tons/year. The two particle sizes overlap.

| Command and question | Input and grain | Calculation and expected interpretation |
|---|---|---|
| `inventory analyze --dataset "$id" --report q01` What is covered? | dataset_version, county_activity, dataset_source, source_artifact, published_cell, region_input, validation_evidence. One row per source role | Preaggregate cell counts and ordered road/region arrays before joining by version and artifact. Expect three source-role entries with paths, versions, checksums and lineage, the same scope, edition, time, units, two pollutants, 16 factors, 32 values, eight totals and a transcription pass. Never sum these repeated counts across sources |
| `inventory analyze --dataset "$id" --report q02` Which keys differ? | Independent expected regions × roads × sizes versus published_cell, road_input and region_input. One row per exception | Lateral pairs, GROUP BY and full-join anti-matches test 32 identities, copies, populated values and dimension coverage. Expect no rows. Equal counts can conceal a replaced key |
| `inventory analyze --dataset "$id" --report q03` Is activity conserved? | county_activity joined to independent road_input and region_input by dataset. One row per region and road | Separate share windows must each give one. Multiply annual million VMT by the two fractions. Partition the 16 allocations by road, region and county for margins. Compare to the county input times each relevant share. MD/MOJ Freeway gives 243.36. No pollutant joins or estimated emissions |
| `inventory analyze --dataset "$id" --report q04` Do printed regional totals agree? | published_cell grouped by dataset, basin and district before joining region_input on those keys and county_activity on dataset. Eight regional pollutant rows | Unpivot the pairs. Return cell sum, printed value, signed and absolute residual, relative percent and status. Three display differences are compatible with nearest-cent rounding. A zero reference gets a diagnostic even at exact agreement |
| `inventory analyze --dataset "$id" --report q05` Which county total? | Separate published_cell and region_input aggregates joined to county_activity by dataset. Two county/year/size rows | Check coverage, then compare independent cell and printed sums. Same residual fields as Q04. Preserve both bases and inspect Q04 for regional cancellation |
| `inventory analyze --dataset "$id" --report q06` Which roads contribute most? | published_cell joins road_input on dataset and road and county_activity on dataset. Eight road/size rows | Partition by dataset, county, year, size and unit. Divide each road mass by its county cell sum. Return road share, mass, contribution percent, descending rank and contribution minus travel share in percentage points. Ties share rank and sort by road. Undefined shares remain null. Local ranks first for both sizes |
| `inventory analyze --dataset "$id" --report q07` What needs investigation? | region_input and road_input product against published_cell by full key, regional residuals and validation_evidence by dataset. One row per finding | Report category, issue, location and optional signed residual. Check dimension and cell gaps, share sums, factor disagreement and residual bounds. Separate integrity failures from display precision, limitations and unresolved references. Run Q02 for exact key diagnostics. Database constraints reject invalid individual values before reporting |

## Denominators and precision

The CSV repeats each road share four times. Summing the repeated column gives four. Summing distinct numerical regional shares loses one legitimate 0.02 because MD/MOJ and MD/SC differ geographically. A direct join of regional totals to cells repeats each regional mass four times. Aggregate each source at its own key first.

The signed difference is cell sum minus the printed reference. The absolute difference is its magnitude. Relative percent uses 100 times the signed difference divided by that same printed reference. SQL uses NULLIF for zero. Four cells and one printed regional total rounded independently to cents permit an absolute residual up to 5 × 0.005 = 0.025. This compatibility test cannot identify the actual cause or quantify model uncertainty. Keep source strings in the hash-pinned files. Use Decimal and NUMERIC for calculations with no early rounding. Python checks exact sums and margins and allows less than 1e-12 percentage points for division precision only. The separate acceptance check formats the two Local percentages to six decimals.

## Observed plans

On the single retained version, PostgreSQL 18.7 `EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF)` for Q03 showed a county sequential scan, dimension bitmap scans, a 4 × 4 nested loop and 16 window rows. Q06 read 16 rows with ix_cell_road, expanded to 32 values and grouped to eight rows before ranking. These are small-data plans. Review statistics, sort memory, index selectivity and version filtering with realistic growth before tuning.

To inspect another run, use the reviewed ID in the shell variable above.

```sh
(cd apps/api && uv run --locked --group data python - "$id" <<'PY'
import sys
from sqlalchemy import text
from ceii.local_db import connection
from ceii.inventory.analytics import SQL
with connection() as db:
    for key in ("q03", "q06"):
        plan = text("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF) " + SQL[key])
        print(*db.scalars(plan, {"dataset": sys.argv[1]}), sep="\n")
PY
)
```

## Estimation reports

Use `estimate_dust analyze --run "$runid" --report q08` from the [estimation runbook](development.md#offline-estimation). A [separate registry](../apps/api/src/ceii/estimation/sql) binds dataset and run, after matching every persisted fact against the verified batch. The counts below are for the reviewed candidate. PM10 and PM2.5 are nested. Select one pollutant, path, scenario and aggregation level before summing. Activity repeats across pollutants.

| Query | Rows | Grain and denominator |
|---|---:|---|
| Q08 | 1500 | 30 executions × 2 sizes × 25 groups. Both region and road populated select a cell. Null road selects a region, null basin and district select a road, all three null select the county. Contribution divides by the corresponding county mass |
| Q09 | 120 | Two baselines × two sizes × 25 cell-based comparisons plus five printed-total comparisons per path and size. The reference column is the denominator |
| Q10 | 16 | Engineering baseline versus Table 5 per region and road. Published lb PM10/million VMT is the denominator |
| Q11 | 56 | 28 applicable variants × two sizes. Compare against the same run and path baseline, with the original parameter and baseline mass as separate denominators |
| Q12 | 30 | One row per scoped check with version, computational status, evidence, unit, scientific result and limitations |

SQL uses NULLIF on zero denominators. Q09–Q11 preserve signed and absolute differences. The Python reconcile command adds path-to-path and printed cell sum versus printed total comparisons. Q08–Q11 do not reimplement fractional powers.

## HTTP analytics

The runtime reads packaged Q04, Q05 and Q09–Q12 SQL without importing either offline runner. [The adapter](../apps/api/src/ceii/api/analytics.py) extends Q09 with a null-safe self-join at matching grain to compare engineering against published-factor baseline. Only the published-cell branch supplies that extra pair. The resulting 120 existing and 50 path comparisons are combined with eight regional Q04 and two county Q05 displayed-sum comparisons, for 180 in total. Q10–Q12 retain the original scientific fields. The HTTP layer projects explicit response schemas. Small bounded filter sets are applied after aggregation.

| Query | Inputs and grain | Independent check |
|---|---|---|
| [Q13](../apps/api/src/ceii/api/q13.sql) | Pinned dataset, run, scenario and grain. Group published cells and selected calculated cells separately from regional printed totals. Partition each mass, activity and rank window by basis, grain, scenario and size before filtering. Return a factor only when common to the group | Q03 activity, Q06 road ranks, Q08 calculated margins, direct Decimal sums and independent display targets |
| Q14 | Three dataset_source links joined to their source_artifact identities. Project parent and digest plus the method's safe agency, canonical URL and locator | Offline comparison with all three pinned registry records and parent relationships |

The [fingerprint](../apps/api/src/ceii/api/selection.py) orders complete scoped JSONB rows under C collation, hashes the array using SHA-256 and checks the run contract and local database identity. The same database configuration must serialize timestamps consistently. A change, including a different serialization, invalidates the preview until fresh verification. The full check is sized for this bounded pilot. Reassess its cost and scope before any larger release.
