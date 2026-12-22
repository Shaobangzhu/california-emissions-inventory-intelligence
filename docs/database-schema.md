# Local candidate schema

The first [Alembic revision](../apps/api/migrations/versions/0001_riverside_versioned_paved_dust_inputs.py) freezes the DDL. The [Core metadata](../apps/api/src/ceii/inventory/schema.py) supports comparison and queries. There is no automatic table creation. One dataset determines the pilot county, year, inventory basis, particle pair and compatible units. A broader scope requires a new contract and review.

| Relation | Primary key | References and meaning | Pilot rows |
|---|---|---|---:|
| source_artifact | artifact | Complete record digest. Parent references the PDF row. Path/version/content digest also unique. Registry JSONB retains acquisition and rights metadata | 3 |
| dataset_version | dataset | Edition, scope, contract, transformation and server time of the successful initial load | 1 |
| dataset_source | dataset, role | Unique link from version to artifact for method, pilot and context | 3 |
| county_activity | dataset | Version FK. Text GEOID, county, year, unit, million annual VMT, wet days, US tons, multiplier, period and profile | 1 |
| road_input | dataset, road | County FK. Travel share and silt loading | 4 |
| region_input | dataset, basin, district | County FK. Regional share and paired printed masses from Tables 10 and 11 | 4 |
| published_cell | dataset, basin, district, road | Composite FKs to region and road. One PM10 factor and two published masses. Source row unique per dataset | 16 |
| validation_evidence | dataset, code | Version FK. Transcription, conservation, precision limitation and external example finding | 4 |

Paired columns preserve the two printed values at the same grain, allowing a row check for PM2.5 ≤ PM10. This yields 16 applicable factors, 32 cell values and eight totals. All measurements use NUMERIC without scale coercion. Lower and upper checks exclude negatives, infinity and PostgreSQL numeric NaN. Fractions are bounded by one. The averaging period, vehicle weight, county VMT, multiplier and PM10 profile denominator are positive. Required fields are non-null. No cascading deletes. The cell primary key serves region lookups. The additional dataset/road index supports road joins.

## Identity and transaction

SHA-256 covers the sorted-key JSON serialization of the version fields and sorted required path/version/content-digest triples. Scope includes geography, year, methodology, basis, pollutants and units. The reviewed contract is `pilot-1`, transformation `pandas-1`. Acquisition time stays in the registry. Execution time is independent. No host paths, optional HTML snapshots or load clocks enter the dataset digest.

The generated test URL is the only target. Check Docker's default socket, checkout label, service, project, image, named volume and mapped loopback port. Verify SQL database, login, server port, PostgreSQL major, schema and revision inside the transaction before any write. Connection, lock and statement timeouts are 3, 4 and 10 seconds. A transaction-scoped advisory lock serializes the same dataset. Unique keys protect concurrent inserts. Resolve artifacts, insert the version and facts, then compare all rows, relationships and SQL results before commit. Existing versions take the same comparison path without updates. A conflict or failed precommit check rolls back everything. A new physical connection verifies persistence. Read operations use repeatable-read snapshots.

## Trace a value

With the reviewed dataset parameter, the following read-only query follows the CSV row to the archived original. Page position five corresponds to Table 10 and field `published_pm10`. The source row is 2 and PDF page is 23 for this example. See the [field dictionary](../data/README.md#data-lifecycle-and-field-dictionary) for the other page positions and context scalar mapping.

```sql
SELECT x.source_row, x.pm10, split_part(x.pages,'/',5) AS table10_page,
       csv.path, csv.sha256, pdf.sha256 AS original, pdf.registry->>'canonical' AS url
FROM published_cell x
JOIN dataset_source l ON l.dataset=x.dataset AND l.role='pilot'
JOIN source_artifact csv ON csv.artifact=l.artifact
JOIN source_artifact pdf ON pdf.artifact=csv.parent
WHERE x.dataset=:dataset AND x.basin='MD' AND x.district='MOJ' AND x.road='Freeway';
```

## Reversal

Run `sh scripts/check-reversal.sh` from the checkout root with the local uv exports. This optional engineering test creates a separate ignored source copy, unique project, new port, new credentials and new volume. It exercises API startup without the data group, checks an empty database, upgrades twice, checks the revision, drift, tables and constraints, reverses to base and asserts removal. The API check then re-upgrades and runs PostgreSQL tests. The script stops its own service and preserves the isolated directory and volume. The revision restricts downgrade to reversal projects. Never use the retained database for reversal.

## Calculation storage

The migration chain is base → 0001_riverside → [0002_estimation](../apps/api/migrations/versions/0002_estimation_versioned_estimation_facts.py). Runtime requires the sole current head. Migration permits the recognized predecessor or a base with no other public relations. The isolated script also tests rejected missing, unknown and multiple revisions, seeds all eight original relations on 0001 with artificial data, compares sorted rows across upgrade, downgrade and re-upgrade, then reverses fully. No retained downgrade is permitted.

| New relation | Grain | Reviewed run |
|---|---|---:|
| calculation_run | SHA-256 run, unique dataset and run pair, edition, engine, contract, policy, verification status and first insertion time | 1 |
| calculation_scenario | dataset, run, path, scenario with before and after parameter, unit and interpretation | 30 |
| calculated_cell | execution key plus basin, district and road. Composite foreign keys to execution and published cell | 480 |
| calculation_finding | run and code, scope, category, severity, result, detail and optional numerical evidence with unit | 30 |

[Identity](../apps/api/src/ceii/estimation/service.py) hashes sorted-key compact JSON of versions including dataset, canonical typed input fields in key order, both paths and ordered scenario definitions. Decimals are strings. Time is excluded. One batch encompasses both baselines and all valid executions. A filtered read shows the corresponding batch ID without inserting it. Change engine, policy or contract when the respective behavior changes. Verification targets the current contract. Preserve prior runs for review with their matching versions.

The loader takes the dataset advisory lock and a transaction-scoped shared lock on the input relations while comparing the verified archive with the database. It inserts once and checks every expected key and value, including scenario metadata and findings, before commit and on a fresh connection. An exception before commit rolls back the batch. On an uncertain commit, verify by run first. Reject conflicting evidence and preserve the database for investigation. Avoid concurrent source loads. No calculation updates or cascading deletes.

Example trace for an atomic PM10 value in annual US short tons, with activity in million VMT/year and adjusted PM10 factor in lb/million VMT. Read original shares from the source relations and apply only the selected scenario in [the experiment catalog](sensitivity-analysis.md). Equation intermediates follow the versioned [method](emissions-methodology.md). The source trace above resolves the PDF and the slash-ordered page list.

```sql
SELECT x.run, x.dataset, r.engine, r.policy, r.executed_at, x.path, x.scenario,
       s.parameter,s.original,s.modified,s.parameter_unit,c.year,c.geoid,
       c.million_vmt_year,a.road_fraction,g.region_fraction,a.silt_g_m2,c.tons,
       c.wet_days,c.days,c.k,c.profile10,c.profile25,p.pages,p.source_row,
       x.annual_vmt_million,x.pm10_lb_per_million_vmt,x.pm10,x.pm25,c.unit
FROM calculated_cell x
JOIN calculation_run r USING (dataset,run)
JOIN calculation_scenario s USING (dataset,run,path,scenario)
JOIN county_activity c USING (dataset)
JOIN road_input a USING (dataset,road)
JOIN region_input g USING (dataset,basin,district)
JOIN published_cell p USING (dataset,basin,district,road)
WHERE x.dataset=:dataset AND x.run=:run AND x.path='published_factor'
  AND x.scenario='baseline' AND x.basin='MD' AND x.district='MOJ' AND x.road='Freeway';
```
