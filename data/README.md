# Source registry and local evidence

The [manifest](manifest.json) records UTC request starts or browser download completion, canonical and final locators, observed bytes, SHA-256, fields, version and lineage. Each path below is relative to data/. HTTP 200 is evidence of access only. All listed originals were acquired and inspected on 2026-12-22. HTML snapshots support only the indicated page claims. Access grants no assumed redistribution rights. Keep agency material and local extracts ignored. Cite CARB, US EPA, Caltrans and US Census Bureau as appropriate. The two derived hashes apply only to the locally generated files. Their source retrieval times are inherited.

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

- `raw/` holds read-only originals by convention. `staging/` is for temporary parsing and visual review. `processed/` holds unapproved typed extracts. `published/` is reserved for separately reviewed, reproducible releases and is empty. No scientific files are read by the running application.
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

Run the [strict inventory gate](../README.md#offline-riverside-benchmark) afterward. It verifies the three complete pinned registry rows and consumes the exact checked bytes. The separate manifest-only check remains useful in CI without local files. The optional GIS reference is the archived ZIP, member `tl_2023_us_county.shp`, GEOID 06065 and accompanying original PRJ. Preserve the archive intact for later map review.
