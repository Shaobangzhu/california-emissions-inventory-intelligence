# Source registry and local evidence

The [manifest](manifest.json) records UTC request starts or browser download completion, canonical and final locators, observed bytes, SHA-256, fields, version and lineage. Each path below is relative to data/. HTTP 200 is evidence of access only. Originals in that manifest were acquired and inspected on 2026-12-22. The separate monitoring register records the 2026-12-23 acquisition. HTML snapshots support only the indicated page claims. Access grants no assumed redistribution rights. Keep agency material and local extracts ignored. Cite CARB, US EPA, Caltrans and US Census Bureau as appropriate. The two derived hashes apply only to the locally generated files. Their source retrieval times are inherited.

## Offline verification and acquisition

Run from the repository root with uv available. Install inspection tools separately from the API. The procedure requires only the specific method edition for the core benchmark. Optional archives are checked when present.

```sh
uv venv --python 3.12.16 .tools/review
uv pip install --python .tools/review/bin/python -r research/requirements.txt
mkdir -p data/raw data/staging data/processed data/published
python3 research/worksheet.py --manifest
```

For a new acquisition, follow the official method link below or copy a verified owner-supplied original to `data/raw/method.pdf`. On a fresh directory the following fetches only that edition and refuses to replace an existing original. If the checksum differs, preserve the new file separately, compare the cover, tables, underlying assumptions and correction notices, then request review of a new version record. Never overwrite an archived edition.

```sh
python3 - <<'PY'
import hashlib, json, pathlib, urllib.request
entry = next(x for x in json.load(open("data/manifest.json")) if x["path"] == "raw/method.pdf")
with urllib.request.urlopen(entry["canonical"], timeout=45) as response:
    payload = response.read()
if not payload.startswith(b"%PDF") or hashlib.sha256(payload).hexdigest() != entry["sha256"]:
    raise SystemExit("Unrecognized source version or response")
with pathlib.Path("data/raw/method.pdf").open("xb") as out:
    out.write(payload)
PY
.tools/review/bin/python research/worksheet.py --extract
.tools/review/bin/python research/worksheet.py
```

The first worksheet run checks the manifest before extraction, writes deterministic LF files and verifies both hashes. The second reads those files directly. Keep differing derivatives separately for investigation. For optional GIS checks save the archived TIGER ZIP as `county.zip` without extraction. For the optional CSV follow the exact [form procedure](../research/scientific-data-feasibility.md#mobile-source-compatibility) and keep the untouched download under `raw/mobile.csv`. Reissued exports or dynamic HTML can change. Use a new snapshot for changed bytes. The browser download has no verified permanent file URL, so the manifest records the inventory page. Never automate undocumented endpoints.

## Data lifecycle and field dictionary

- `raw/` holds read-only originals by convention. `staging/` is for temporary parsing and visual review. `processed/` holds unapproved typed extracts. `published/` holds ignored [static review candidates](../docs/public-demo.md) and private digest records. A candidate requires owner approval for publication. No API handler reads scientific files. The private launcher verifies separately selected offline projections before serving.
- `pilot.csv` has one record per year, GEOID, basin, district and road. Preserve text GEOID 06065. County and year follow the Table 2 scope and Census identity. The slash-delimited `pages` field lists Section 7.9 pages for Tables 2, 3, 4, 5, 10 and 11 in order. These provide road_fraction, region_fraction, silt_g_m2, pm10_lb_per_million_vmt, published_pm10 and published_pm25. Fractions repeat across the opposite dimension and are summed once per unique member. The two published columns share the unit field. No row totals are road cells.
- `context.json` stores county million_vmt_year once (T2), wet_days (T7), tons (T6), k and days (p. 5), profile471 in fine then PM10 order (T8), and row_totals keyed by basin/district in PM10 then PM2.5 order (T10–11). `table13_steps` contains eight rows in printed order for the separate worked case. Step 3 is one scalar, Step 5 has four factors, other rows include a final total. Keep decimal strings through parsing.
- Status refers to the named use in the review. The functional-class reports and count feeds are blocked as replacements for activity. The method and pilot pass for transcription. See the decision matrix for scientific limits.

## Retrieved material


| File and source | Scope | Evidence | Use |
|---|---|---|---|
| [raw/index.html](https://ww2.arb.ca.gov/area-source-inventory-methodologies) | CARB, 2023 cycle | Paved Road Dust row | PASS |
| [raw/category.html](https://ww2.arb.ca.gov/carb-miscellaneous-process-methodologies-paved-road-dust) | CARB, September 2026 | September update | PASS |
| [raw/dust.html](https://ww2.arb.ca.gov/resources/documents/miscellaneous-processes-paved-road-dust-paved-entrained-road-dust) | CARB, 2026 | Changes in Methodology | PASS |
| [raw/method.pdf](https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf) | CARB, September 2026 | pp. 4-7,9-16,18,20,23-26,31-36 | PASS |
| [raw/ap42.pdf](https://www.epa.gov/sites/default/files/2020-10/documents/13.2.1_paved_roads.pdf) | US EPA, January 2011 | pp. 4-5, multiplier table and Eq. 2 | PASS |
| [raw/community.pdf](https://ww2.arb.ca.gov/sites/default/files/2019-12/Community_Inventory_Key_Elements_AB617_Communities_2019_acc.pdf) | CARB, 2019 posting | p. 1, sources and base year | CONDITIONAL PASS |
| [raw/county.zip](https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/tl_2023_us_county.zip) | US Census Bureau, TIGER/Line 2023 | GEOID and NAME, NAD83 polygon | PASS |
| [raw/hpms.html](https://dot.ca.gov/programs/research-innovation-system-information/highway-performance-monitoring-system) | Caltrans, 2026 access | Road Data list | PASS |
| [raw/current22.pdf](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/hpms/hpms-2022-prd-v2-a11y.pdf) | Caltrans, HPMS 2022 accessible v2 | PDF 4, Tables 2,4,6,7 and PDF 148 | BLOCKED |
| [raw/hpms22.pdf](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/california-public-road-data/prd2022.pdf) | Caltrans, PRD 2022 alternate | PDF 4 and 148, Table 7 | BLOCKED |
| [raw/prd.pdf](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/california-public-road-data/prd2023.pdf) | Caltrans, PRD 2023 alternate | PDF 93 printed 84, Table 6 jurisdiction and total | CONDITIONAL PASS |
| [raw/current23.pdf](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/hpms/hpms-2023-prd.pdf) | Caltrans, HPMS 2023 linked edition | PDF 93 printed 84, Table 6 jurisdiction and total | CONDITIONAL PASS |
| [raw/traffic.html](https://dot.ca.gov/programs/traffic-operations/census/traffic-volumes) | Caltrans, 2026 access | Annual Average Daily Traffic | BLOCKED |
| [raw/pems.html](https://pems.dot.ca.gov/) | Caltrans, 2026 upgrade notice | District 08, 5-minute downloads | BLOCKED |
| [raw/emfac.html](https://emfac.arb.ca.gov/emissions-inventory/) | CARB, 2021 v1.0.2 and 2025 v2.2.0 | Model, region, year, fuel and unit selectors | PASS |
| [raw/guide.html](https://emfac.arb.ca.gov/emfac2025-usersguide/uchap/ch7.output.html) | CARB, EMFAC2025 | 7.1 and Table 7.2 process definitions | CONDITIONAL PASS |
| [raw/tech.html](https://emfac.arb.ca.gov/emfac2025-techdoc/) | CARB, EMFAC2025 | Redirect tag to techdoc.html | CONDITIONAL PASS |
| [raw/tech25.html](https://emfac.arb.ca.gov/emfac2025-techdoc/techdoc.html) | CARB, EMFAC2025 | Chapters 5-6 and version appendix links | CONDITIONAL PASS |
| [raw/updates.html](https://emfac.arb.ca.gov/emfac2025-techdoc/tchap/appendices-version-updates.html) | CARB, EMFAC2025 v2.2.0 | December 2026 entries | PASS |
| [raw/memo21.pdf](https://ww2.arb.ca.gov/sites/default/files/2022-05/v102%20Updates%20Memo%20%281%29_0.pdf) | CARB, EMFAC2021 v1.0.2 | May 2 p. 1 | PASS |
| [raw/epa.html](https://www.epa.gov/state-and-local-transportation/policy-and-technical-guidance-state-and-local-transportation) | US EPA, 2026 access | Use of EMFAC model in California | CONDITIONAL PASS |
| [raw/mobile.csv](https://emfac.arb.ca.gov/emissions-inventory/) | CARB, EMFAC2021 v1.0.2 | Metadata 1-10 and rows 13-141, PM process columns | CONDITIONAL PASS |
| [processed/pilot.csv](https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf) | CEII from CARB, September 2026 | Tables 2/3/4/5/10/11, per-row pages | PASS |
| [processed/context.json](https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf) | CEII from CARB, September 2026 | pp. 5,7,16,18,20,23-26,33 | PASS |

## Reusing an existing archive

The extraction command above is for an empty derivative directory. For partial recovery use the following isolated procedure from the repository root with the verified PDF in place. It checks the registry and all existing matches first, regenerates in temporary storage and installs only absent matching outputs. Preserve any conflict and seek edition review.

```sh
.tools/review/bin/python - <<'PY'
import pathlib, shutil, sys, tempfile
sys.path.insert(0, "research")
import worksheet
worksheet.verify()
data = worksheet.DATA
with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "raw").mkdir()
    for name in ("manifest.json", "raw/method.pdf"):
        shutil.copyfile(data / name, root / name)
    worksheet.DATA = root
    worksheet.verify()
    worksheet.extract()
    worksheet.verify()
    (data / "processed").mkdir(exist_ok=True)
    for name in ("processed/pilot.csv", "processed/context.json"):
        if not (data / name).exists():
            with (data / name).open("xb") as out:
                out.write((root / name).read_bytes())
PY
```

Run the [strict inventory gate](../docs/development.md#offline-riverside-benchmark) afterward. It verifies the three complete pinned registry rows and consumes the exact checked bytes. The separate manifest-only check remains useful in CI without local files. The optional GIS reference is the archived ZIP, member `tl_2023_us_county.shp`, GEOID 06065 and accompanying original PRJ. Preserve the archive intact for later map review.

## Monitoring archive

The [independent register](monitoring.json) records UTC request starts, canonical and final URLs, sizes, checksums and uses. The [Census ZIP](manifest.json) stays in its original registry. Use the separate review environment from [Offline verification](#offline-verification-and-acquisition). On a fresh installation run the following from the root. Acquire uses only fixed official links and creates new originals exclusively. Annual archive refreshes and dynamic site records can change bytes. Preserve any mismatch for review. Restore matching owner-held originals in a separate installation or request a new edition review.

```sh
mkdir -p data/raw data/processed
python3 - <<'PY'
import hashlib, json, pathlib, urllib.request
root = pathlib.Path("data")
item, = [r for r in json.loads((root / "manifest.json").read_text()) if r["path"] == "raw/county.zip"]
target = root / item["path"]
if not target.exists():
    with urllib.request.urlopen(item["canonical"], timeout=120) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != item["sha256"]:
        raise SystemExit("Unexpected Census edition")
    with target.open("xb") as output:
        output.write(raw)
PY
.tools/review/bin/python research/monitoring.py acquire
.tools/review/bin/python research/monitoring.py validate
.tools/review/bin/python research/monitoring.py build
.tools/review/bin/python research/monitoring.py build
.tools/review/bin/python research/monitoring.py verify
.tools/review/bin/python research/monitoring_acceptance.py
```

Validate is a dry run. Build writes only an absent matching projection. Verify regenerates it and compares saved bytes. Each prints the SHA-256 digest. Require exit zero before using an identifier. The second build must preserve the same file. The launcher requires the reviewed originals and output. The selection is `a7cbbea6bde50f25060fa71c5cce61d044de40e6f43361dec1fbcf2873b4939e`. The acquisition directory is `data/raw/monitoring-2023/` and the projection is `data/processed/monitoring-<digest>.json`. Keep retrieval metadata alongside each new original. The registered hashes protect exact editions and bind the registry to the output.

### Fields and qualifications

- [South Coast AQMD Air Quality 2023, page 2](https://www.aqmd.gov/docs/default-source/air-quality/historical-data-by-year/2023-air-quality-data-tables.pdf#page=2) supplies eight Riverside rows. Identify the nine-character AQS ID in its own column. Read the day count, 24-hour maximum and annual arithmetic mean separately for each pollutant. Preserve concentration tokens as decimal strings in µg/m³. Skip the intervening exceedance and percentile fields. The second check uses independently specified rectangular text boxes.
- Note g combines Federal Reference Method and Federal Equivalent Method data and describes exclusions of certain high-wind readings of at least 155 µg/m³. Do not apply a numeric cutoff to published statistics. Note i describes PM2.5 reference monitoring with gap supplementation by equivalent or special purpose measurements in Metropolitan Riverside, and exclusions attributed to fireworks. The double asterisk denotes Salton Sea Air Basin. The table does not establish particular peak dates or an instrument for each day.
- Exclude Temecula Valley and Coachella Valley 2 because both groups are blank. For Banning, Lake Elsinore and Mecca the fine group is blank. Treat this as unreported in the table, without inferring instrument absence. Mira Loma, Rubidoux and Palm Springs report both sizes. A reported zero stays numeric. Unexpected tokens or partial groups block the projection.
- Cross-check district IDs against four CARB QA records or the Banning Airport and Lake Elsinore network plans on page 3. [EPA AirData](https://aqs.epa.gov/aqsweb/airdata/download_files.html) supplies the June 2026 site directory and 2023 annual monitor edition. Match state, county and padded site components. Require dates spanning 2023 and consistent locations for parameter 81102 and, where reported, 88101. Use only EPA location metadata. The [Palm Springs fire station](https://ww3.arb.ca.gov/carbapps/qaweb/iframe_site2.php?s_arb_code=33137) closed April 1, 2026. Its replacement is outside 2023. Secondary positions differ by less than 0.0002° per axis. Preserve EPA precision separately.
- Coordinates are decimal degrees. Named lat/lon strings retain source scale. Map positions and the ring use longitude then latitude. Mira Loma is NAD83 and the other five are WGS84. The locator treats them as coincident at county scale, with no survey precision claimed. The SDK projects the display coordinates to Web Mercator. The 2023 TIGER/Line PRJ is geographic NAD83. Select one valid Riverside polygon by name and text GEOID 06065. Simplify with topology preservation at 0.001° and verify Hausdorff distance and containment before and after. The ring has 152 positions. Original bounds are −117.676684, 33.425888, −114.434949, 34.079884.
- Attribute South Coast AQMD, CARB, EPA and the US Census Bureau. Private research review only. Public availability conveys no assumed redistribution rights. Keep station files, boundary geometry and table rows out of source control and application bundles. Only the separately selected static candidate may contain the reviewed fields and generalized geography.
