# Riverside data engineering

The [runbook](development.md#offline-riverside-benchmark) uses the API project's locked `data` group. Pandas handles grouping, typed frames and joins. Its NumPy dependency supports frame operations. Decimal objects preserve the printed values. The research environment separately pins PDF, shapefile and geometry readers. FastAPI, the browser and Alembic have no ingestion hooks.

```mermaid
flowchart LR
  A[Archived Section 7.9 PDF] --> B[Isolated worksheet extraction]
  B --> C[Pilot CSV and context JSON]
  A --> D[Manifest pins and byte checks]
  C --> D
  D --> E[Strict parsing and Pandas normalization]
  E --> F[Dimensions and published facts]
  F --> G[Protected PostgreSQL transaction]
  G --> H[Fresh connection and seven reports]
  F --> I[Independent Decimal aggregation]
  I --> H
  H --> J[Local review]
  K[Caltrans and EMFAC] --> L[Separate activity comparison]
  M[Census archive] --> N[Geometry verification]
```

## Contract and failure handling

- `inspect` requires the three approved records and files. Complete sorted-key JSON record digests pin the original identifiers, sizes, hashes, schema, timestamp, edition, URLs, rights and extraction history. Review the [manifest](../data/manifest.json) before updating any pin. Single-level raw and processed paths must resolve inside the data root without symlinks. An available file with conflicting bytes fails inspection. An absent optional file appears as unverified. Required immutable byte strings go directly to parsing.
- `validate` first checks exact headers and record widths with strict CSV decoding, then constructs a string DataFrame without implicit missing-value conversion. Year becomes an integer. GEOID remains text. Source rows start at 2. Every structural token, road, region and ordered six-page sequence must match the edition. Duplicate JSON keys and wrong shapes fail. Profile 471 lists PM2.5 first. Printed regional totals list PM10 first. Ingestion checks Table 13 shape. The estimation service separately evaluates its rounding intervals.
- Explicit decimal tokens allow up to 12 digits on either side of the point. Keep zero. Reject absent, suppressed, inapplicable, invalid, negative and nonfinite required measurements. No imputation or silent deduplication. A finding names its severity, code, artifact, record, location and field. Exit 1 indicates a validation or operational failure, 2 a usage error. Successful commands emit ordered JSON with exact decimals as strings.
- A group must have one distinct attribute value before extracting the first. Road fractions, silt and the repeated factor agree by road. Region fractions agree by basin and district. Match the dimension product to the 16 cells one-to-one. Reconcile both share vectors, each activity margin, county conservation and published particle nesting. Keep activity allocation separate from mass.
- `load --local-test` repeats all checks. The [database contract](database-schema.md) covers locking and replay. If a connection fails around commit, use `verify` on the named candidate when service returns. A completed commit cannot be undone by a subsequent connection failure. Replaying identical files checks the complete result. Never reset the volume or replace a conflicting dataset. Recover missing files through [isolated extraction](../data/README.md#reusing-an-existing-archive). Hold changed editions for review.
- `verify` compares every source and scientific row plus [seven SQL reports](sql-analytics.md) with normalized input on a fresh read-only snapshot. `analyze` uses only stored data. Compare the reviewed edition independently with `research/acceptance.py`. Publication requires owner and rights review.

## Scientific interpretation

CARB's September 2026 Section 7.9 covers the 2023 inventory. The reported travel shares use 2022 HPMS and the wet-day mean covers 2013–2023. Weight is in US tons, silt in g/m² and the PM10 factor in lb per million vehicle-miles. PM2.5 is contained in PM10. Report both separately in US short tons/year. The published uncontrolled primary emission estimates establish no ambient concentration, secondary PM, exposure, health effect, tire material loss, compliance, endorsement or community inventory.

Local roads carry 7% of displayed travel but contribute about 52.91% of published PM10 road cells. The method assigns Local roads much more loose surface material per square metre and consequently a much higher emission factor per mile. The high modeled mass per mile outweighs the smaller travel share. The historical silt proxy and 1995–97 samples cannot describe present-day variability. The earlier worksheet's 53.20% uses the displayed Table 5 factors and travel shares. The two percentages use different numerators and denominators. The original input relations store published cells and printed totals. [Calculated facts](database-schema.md#calculation-storage) use separate tables. See [scientific evidence](../research/scientific-data-feasibility.md) for both calculation paths and missing upstream precision.

The [activity check](../research/activity.py) verifies the ledger and reuses the worksheet's optional geometry and fleet checks. Caltrans Table 6 on PDF page 93 uses the final DVMT column of RIVERSIDE TOTAL. RIVERSIDE COUNTY covers one jurisdiction. Maintained road miles measure length. Multiply thousand daily vehicle-miles by 365/1000. Sum the public EMFAC2021 v1.0.2 Total VMT field in miles/year and divide by one million. The export is Riverside County, 2023 Annual, all EMFAC202X categories and fuels, aggregate speed and model year. RUNEX, IDLEX and STREX form TOTEX. TOTEX plus PMTW and PMBW forms TOTAL within the worksheet tolerance. Count each process once. Preserve numerical zeros and leave missing fleet combinations unknown.

The public fleet, public roads and planning inputs differ in coverage and processing. Never average or substitute them. The Census NAD83 county polygon supports map context only. It supplies neither basin/district, tract or AB 617 boundaries nor an activity allocation. Keep the [agency attribution and access conditions](../data/README.md) with all local evidence. Public access gives no presumed redistribution right.
