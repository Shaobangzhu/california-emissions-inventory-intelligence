# Riverside paved road dust feasibility

**Decision of December 22, 2026 · CONDITIONAL PASS for a printed-input benchmark.** The smallest defensible scope is an offline arithmetic comparison for one county, calendar year 2023, four road classes, four basin/district combinations and two nested sizes of uncontrolled primary dust. The 16 printed cells per size and four printed totals per size remain reference estimates. Upstream reconstruction, independent observational validation, spatial allocation below county and mobile contribution shares are blocked. No inventory is published. Owner review remains open.

## Source ledger and version control

The [source registry](../data/README.md) lists every acquisition and its use. The [machine ledger](../data/manifest.json) records request times in UTC, URLs, byte counts, hashes and limitations. No credentials, private endpoints or unverified downloads were used. No redistribution clearance is assumed. The raw files and local extracts remain outside version control.

The [CARB index](https://ww2.arb.ca.gov/area-source-inventory-methodologies) places this category in the 2023 base-year cycle and shows September 2026 as both finalized and updated. The [edition listing](https://ww2.arb.ca.gov/carb-miscellaneous-process-methodologies-paved-road-dust) links September 2026 ahead of March 2021, March 2018, November 2016 and August 1997. The [category summary](https://ww2.arb.ca.gov/resources/documents/miscellaneous-processes-paved-road-dust-paved-entrained-road-dust) links the same [Section 7.9 PDF](https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf). Its cover says September 2026, pp. 4 and 20 identify 2023 and p. 31 confirms uncontrolled estimates. Page 36 ends with June 2025, following preparation in 2014 and revisions in 2016, 2018 and 2021. Treat this as incomplete change history. No separate subsequent correction or explanation for the Major cell appeared on these pages. The filename suffix does not establish a correction. Do not infer a June-to-September delta without versioned documents.

Page 34 and the category summary describe updated EMFAC2021 and planning activity, 2022 HPMS shares, a weight change from 2.4 to 2.8 tons, 2013–2023 gridMET and COABDIS estimates. Their approximate 3% statewide decrease is contextual and cannot be applied to Riverside. Archive future editions separately, compare pages and rerun both paths before changing a baseline.

### Reproduction and independent reading

Use the [acquisition instructions](../data/README.md) and `.tools/review/bin/python research/worksheet.py --extract`. The archived original is 672,387 bytes with SHA-256 `e92ab70b5163418d2c8b4acbc538be48b66b872b504f1213a1b2e0f4faed4b66`. PyMuPDF sorted text was compared with visual renderings of page regions, including headings, unit superscripts, road order, basin/district keys, footnotes, exponents and the worked example. Sorted text alone flattens superscripts. Road cells and worked steps are extracted directly. Selected scalar transcriptions are checked against the text layer and exact source digest. This is a second reading by the same reviewer, with no independent field data or second human sign-off.

The local CSV has 16 unique year/GEOID/basin/district/road keys, zero blank fields, zero zero-valued measurements, no suppressed entries and no nonfinite or negative values. All printed PM2.5 cells are bounded by PM10. The context file contains one county activity, four paired totals and a separate eight-step worked example. Fractions repeat for inspection. Sum each dimension over its own unique keys. Recreated files matched both derivative hashes. A fresh CI run checks the manifest structure and synthetic negative cases only.

## Method and input dimensions

Resuspension of loose material by vehicle travel on public and industrial paved roads is the target. Page 4 excludes construction, exhaust, brake and tire wear and supplies no annual method for unspecified roads. Silt loading represents surface material up to 75 µm per area. CARB identifies 83 tests behind the regression. Use the following daily precipitation adjustment from [EPA AP-42 Section 13.2.1](https://www.epa.gov/sites/default/files/2020-10/documents/13.2.1_paved_roads.pdf), January 2011, pp. 4–5, Table 13.2.1-1 and Eq. 2, as printed on CARB p. 5.

```text
EF10 [lb/vehicle-mile] = 0.0022 × sL^0.91 × W^1.02 × (1 − P/(4N))
M10 [US short tons/year] = V × f_road × f_region × EF10_million / 2000
M2.5 = M10 × 0.0686 / 0.4572
```

V is 23,400 million vehicle-miles/year (T2 p. 7). For the equation path multiply EF10 by one million once. For the factor path take T5 directly. Both are annual activity times an adjusted per-distance factor. Neither needs a second rain correction or another 365. The 2,000 divisor converts pounds to US short tons. Use decimal arithmetic through aggregation and round only for display.

| Road | HPMS mapping T1 p. 6 | Share T2 | sL g/m² T4 p. 13 | T5 lb/million VMT pp. 14–15 | Equation in same units |
|---|---|---:|---:|---:|---:|
| Freeway | Interstate and other freeway/expressway principal arterials | 0.52 | 0.015 | 134.36 | 134.356723 |
| Major | Other principal and minor arterials | 0.28 | 0.08 | 616.36 | 616.351199 |
| Collector | Major collector | 0.13 | 0.08 | 616.36 | 616.351199 |
| Local | Minor collector and local | 0.07 | 0.84 | 5237.43 | 5237.336851 |

T4a defaults are 0.015, 0.032, 0.032 and 0.32. Use the low-ADT Riverside/San Bernardino BACM subset for Major and Collector. The comparison high-ADT Los Angeles/Orange value is 0.013. T4b rounds 0.08/0.013 to 6.2 and scales the 0.135 local proxy to 0.837, printed 0.84. Use the printed endpoint. ADT means average daily traffic and BACM means best available control measure. The original dataset of 42 measurements from 1995–97 (pp. 31, 40–41) cannot establish current local variability. EPA recommends site-specific sampling and describes a two-level quality downgrade for default table selection. Precise arithmetic does not reduce input uncertainty.

T6 p. 16 reports W = 2.8 US tons using statewide fleet weighting. T7 p. 18 reports P = 34.9 mean wet days/year for 2013–2023. N = 365. Use ≥0.01 inch at least at one site in a county per p. 5, T7 and p. 34. Page 32 assumption 8 and p. 36 use strict greater-than wording. Keep the published mean without inferring how equality was coded in gridMET processing. County uniformity and statewide weight are assumptions.

T8 p. 20, Profile 471, gives PM10/total 0.4572 and PM2.5/total 0.0686. Step 7 on p. 33 gives their ratio, approximately 0.1500437445. The 15% description is rounded. Pages 31 and 34–35 explain sparse profile measurements, the historical revision from 16.9% and why CARB does not adopt the AP-42 25% approximation for these conditions. Never add nested fractions. T9 pp. 21–22 concerns total PM and T12 pp. 28–30 concerns monthly allocation. Neither is a target output.

## Riverside reference and comparison

T3 pp. 9–11 derives regional VMT fractions within county from EMFAC. Use basin and district together under text GEOID 06065. Each T5 row repeats the same four factors. The table pairs **PM10 / PM2.5**, in short tons/year, from T10 pp. 23–24 and T11 pp. 25–26. Final column contains separate printed totals.

| Basin/district | Share | Freeway | Major | Collector | Local | Printed total |
|---|---:|---:|---:|---:|---:|---:|
| MD/MOJ | 0.02 | 19.21 / 2.88 | 46.90 / 7.04 | 22.85 / 3.43 | 99.96 / 15.00 | 188.92 / 28.35 |
| MD/SC | 0.02 | 13.69 / 2.05 | 33.43 / 5.02 | 16.29 / 2.44 | 71.25 / 10.69 | 134.65 / 20.20 |
| SC/SC | 0.76 | 618.41 / 92.79 | 1510.09 / 226.58 | 735.76 / 110.40 | 3218.57 / 482.93 | 6082.83 / 912.69 |
| SS/SC | 0.20 | 165.26 / 24.80 | 403.54 / 60.55 | 196.62 / 29.50 | 860.09 / 129.05 | 1625.50 / 243.90 |

Both unique share vectors sum to 1.00. The Cartesian allocation conserves 23,400 million VMT and its mass equals the direct road-weighted county sum. No land area weighting occurs. MD/MOJ Freeway uses 23,400 × 0.52 × 0.02 = 243.36 million VMT. Multiplying by 134.36 and dividing by 2,000 gives 16.3489248. The fine result is 2.45305390. Against the printed 19.21 and 2.88, signed differences are −2.8610752 and −0.42694610, absolute 2.8610752 and 0.42694610, relative −14.893676% and −14.824517%.

All differences below are calculated minus reference. Relative difference is 100 times that difference divided by the indicated published reference. When the reference is zero report the absolute difference and leave the percentage undefined.

| Size and basis | Calculated | Reference | Signed | Absolute | Relative |
|---|---:|---:|---:|---:|---:|
| PM10 cells vs row totals | 8031.92 | 8031.90 | +0.02 | 0.02 | +0.000249% |
| PM10 T5 vs row totals | 8063.580330 | 8031.90 | +31.680330 | 31.680330 | +0.394431% |
| PM10 equation vs row totals | 8063.441886 | 8031.90 | +31.541886 | 31.541886 | +0.392708% |
| PM10 T5 vs cells | 8063.580330 | 8031.92 | +31.660330 | 31.660330 | +0.394181% |
| PM10 equation vs cells | 8063.441886 | 8031.92 | +31.521886 | 31.521886 | +0.392458% |
| PM2.5 cells vs row totals | 1205.15 | 1205.14 | +0.01 | 0.01 | +0.000830% |
| PM2.5 T5 vs row totals | 1209.889787 | 1205.14 | +4.749787 | 4.749787 | +0.394127% |
| PM2.5 equation vs row totals | 1209.869014 | 1205.14 | +4.729014 | 4.729014 | +0.392404% |
| PM2.5 T5 vs cells | 1209.889787 | 1205.15 | +4.739787 | 4.739787 | +0.393294% |
| PM2.5 equation vs cells | 1209.869014 | 1205.15 | +4.719014 | 4.719014 | +0.391571% |

Cell sum minus printed row total in table order is 0, +0.01, 0, +0.01 for PM10 and 0, 0, +0.01, 0 for PM2.5. Independent nearest-cent rounding permits at most 5 × 0.005 per row and 20 × 0.005 countywide. That explains compatibility of display sums only. The reconstruction residuals exceed output rounding alone. A 0.005 shift between the lowest and highest factor roads could change the county result by 298.529595 tons/year with total share fixed. This illustrates the sensitivity of two-decimal activity shares, without fitting a hidden vector. The equation factors also differ from T5 beyond simple cent rounding in some classes. Input precision and processing details remain unknown.

The two MD shares each print as 0.02. The PM10 row totals imply mass shares 0.023521 and 0.016764, both within the 0.015–0.025 display interval. Equal printed inputs necessarily predict equal totals. Higher precision is plausible. Mass-derived fractions are diagnostics only and must never replace the underlying travel shares.

**Why dust and travel shares differ.** Local streets account for 7% of displayed travel. The method assigns much more loose material per square meter there, so a mile can raise more dust. Local roads account for about 53.20% of the T5 calculation. This is a modeled result, with no local air sample behind that percentage.

## External arithmetic case

El Dorado, Lake Tahoe basin LT/ED, T13 pp. 32–33. Steps 1–3 show 1,890 million VMT, shares 0.22/0.54/0.12/0.12 and regional fraction 0.24. Step 2 gives 415.80/1020.60/226.80/226.80 million VMT. Step 4 prints total 453.60, while its displayed cells sum to 453.59. Step 5 mentions P = 108.5 and supplies the factors. Step 6 points to Step 3 for factors despite their location in Step 5. The worksheet uses the printed Step 4 and Step 5 operands. Reference below is Step 6 PM10.

| Road | Million VMT | EF | Calculated | Printed | Signed | Absolute | Relative | Possible product / 2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Freeway | 99.79 | 127.42 | 6.35762090 | 6.36 | −0.00237910 | 0.00237910 | −0.037407% | 6.357053–6.358189 |
| Major | 244.94 | 253.91 | 31.09635770 | 31.01 | +0.08635770 | 0.08635770 | +0.278483% | 31.095111–31.097605 |
| Collector | 54.43 | 253.91 | 6.91016065 | 6.91 | +0.00016065 | 0.00016065 | +0.002325% | 6.909390–6.910932 |
| Local | 54.43 | 2063.83 | 56.16713345 | 56.17 | −0.00286655 | 0.00286655 | −0.005103% | 56.161838–56.172429 |
| Sum | | | 100.53127270 | 100.45 | +0.08127270 | 0.08127270 | +0.080909% | 100.523391–100.539154 |

For positive printed operands x and y, bound the product by using both minus 0.005 and both plus 0.005. Compare with the displayed result ±0.005. Freeway rounds to 6.36. Major rounds to 31.10, disjoint from 31.005–31.015. The visually confirmed 31.01 makes the printed Step 6 cells sum to the printed 100.45, but the product interval and four-road sum cannot be reconciled by this rounding mechanism. Carry this as an unresolved internal inconsistency. No attribution of cause or silent correction. Even retaining the unrounded Step 4 products from the earlier shares gives 100.53422568.

T13 Steps 7 and 8 print totals of 15.05 and 219.71. The separate LT/ED T10 and T11 rows on pp. 23 and 25 give 101.57 and 15.24. The text flags rounding differences across tables. A cross-table warning does not resolve the within-example discrepancy.

## Compatibility beyond the benchmark

**County geometry.** The [2023 TIGER/Line archive](https://www2.census.gov/geo/tiger/TIGER2023/COUNTY/tl_2023_us_county.zip) contains SHP, SHX, DBF, CPG, PRJ and XML metadata. Pyshp found one text GEOID 06065 named Riverside. Shapely reported a valid nonempty Polygon. NAD83 geographic degrees from the PRJ, west/south/east/north −117.676684, 33.425888, −114.434949, 34.079884, are plausible for inland southern California. Attribute US Census Bureau, TIGER/Line 2023. Use for county context only. Preserve original precision, transform explicitly for web display and avoid parcel or survey claims. No basin, district, tract or community overlay is supplied.

**Activity.** Both versions of [Caltrans 2023 public road data](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/hpms/hpms-2023-prd.pdf) checked at PDF p. 93, printed p. 84, T6 show RIVERSIDE TOTAL 9,693.11 rural plus 48,503.76 urbanized = 58,196.87 thousand daily VMT. RIVERSIDE COUNTY alone is the 4,730.23 jurisdiction line. A simple 365-day conversion gives 21,241.85755 million annual miles, 2,158.14245 below T2. Coverage and planning inputs differ. Do not substitute it.

[HPMS 2022](https://dot.ca.gov/-/media/dot-media/programs/research-innovation-system-information/documents/hpms/hpms-2022-prd-v2-a11y.pdf) T7 printed p. 143 lists seven classes for Riverside but measures 9,803.93 **road miles**. T2 is aggregated by class, T4 by urban area and T6 by jurisdiction. The county-by-class paved DVMT matrix cited in Section 7.9 ref. 7 remains unverified. [Traffic counts](https://dot.ca.gov/programs/traffic-operations/census/traffic-volumes) describe sampled state-highway annual ADT for an October–September count year. Vehicle counts need matched segment lengths, complete coverage and time reconciliation. [PeMS](https://pems.dot.ca.gov/) offered district five-minute aggregates and station files during an upgrade. District 08 coverage does not establish all county roads, complete 2023 history or missing-detector corrections.

### Mobile source compatibility

On [EMFAC Inventory](https://emfac.arb.ca.gov/emissions-inventory/) select Onroad Emissions, EMFAC2021 v1.0.2, County, Riverside only, 2023 only, Annual, EMFAC202X all categories, aggregate model year and speed, all fuels and **tons / year**, then Download as CSV. The form also offers rates, tons per operation day, seasonal alternatives, sub-area and other regional groups. Annual selects the scenario. The output-unit control determines the time basis. No rate-to-inventory conversion was performed.

One original, `EMFAC2021EI-EMFAC202XClass-Riverside-2023-Annual-20261221223437.csv`, 105,988 bytes, is preserved locally as mobile.csv. The ten metadata lines and line 12 header document miles/year, trips/year and tons/year. There are 129 unique category/fuel rows, 68 columns and 52 categories. Diesel, electricity, natural gas, gasoline and plug-in hybrid have 48, 35, 29, 13 and 4 rows respectively. This is a sparse fleet, with no evidence that absent combinations mean zero. The county export lacks COABDIS, road class, speed bins and model-year detail. Total VMT sums to 19,906.683419 million miles/year. CARB ref. 6 names 1.0.2-mpo011 and combines planning data. The public dropdown does not prove identical activity or adjustments.

For both PM sizes, RUNEX, IDLEX and STREX are running, idle and start exhaust. Their sum matches TOTEX. Adding PMTW tire and PMBW brake wear to TOTEX matches TOTAL within 1e−10 tons/year per record. Never add the component and subtotal representations together. No blanks occurred in those PM fields. There are respectively 35, 60, 112, 35, 2, 2 and 1 numeric zeros per size in that column order. All 35 electric rows have zero exhaust, consistent with powertrain structure. Both PTO rows have zero tire and brake wear. Preserve the latter as reported zeros pending applicability review. Direct vehicle totals exclude any identified resuspension field. No cross-source share is inferred.

The [2021 change memo](https://ww2.arb.ca.gov/sites/default/files/2022-05/v102%20Updates%20Memo%20%281%29_0.pdf) records the May 2022 patch. The [2025 output guide](https://emfac.arb.ca.gov/emfac2025-usersguide/uchap/ch7.output.html) distinguishes inventory files from rates and defines processes in Table 7.2. It is no substitute for the observed 2021 header. The web form labels 2025 v2.2.0 current and also offers v2.0.0. The [technical appendix](https://emfac.arb.ca.gov/emfac2025-techdoc/tchap/appendices-version-updates.html) lists v2.1.0 in March and v2.1.1 in May 2026. December v2.2.0 corrects natural gas OBUS zero running exhaust and diesel T7 SWCV deterioration and revises fleet assumptions. A distinct partial-CTC variant is described as submitted. No 2025 export or retroactive adjustment of 2021 was made.

[US EPA guidance](https://www.epa.gov/state-and-local-transportation/policy-and-technical-guidance-state-and-local-transportation) describes EMFAC2021 with November 21, 2025 adjustments and May 6, 2026 HD I/M adjustments replacing the interim set. The CARB form flags 2025 as unapproved for SIP and conformity use at review. No off-model adjustment was applied here. State Implementation Plans use regulated inventories for air-quality planning and attainment demonstrations. An exploratory estimate establishes no regulatory suitability. [AB 617 guidance](https://ww2.arb.ca.gov/sites/default/files/2019-12/Community_Inventory_Key_Elements_AB617_Communities_2019_acc.pdf) requires community-specific scope and base-year alignment. A credible community analysis needs approved boundaries, road links, local class activity, district source coverage, crosswalks and spatial QA. County totals cannot be spread by polygon area.

## Decision matrix and next checks

| Dependency or claim | Rating | Evidence, risk and required action | Owner / stage |
|---|---|---|---|
| Edition, transcriptions and method definitions | PASS | Verified hash, T1–8, T10–11 and T13. Recheck any changed bytes | Data reviewer / 2 |
| P0 displayed-input comparison | CONDITIONAL PASS | Reproducible arithmetic with residuals. Preserve both paths and exceptions | Science owner / 3 |
| External arithmetic investigation | PASS | Step 6 disjoint intervals documented. Retain regression for detection | QA / 3 |
| Major agreement and exact agency replication | BLOCKED | Seek source clarification, full-precision shares, silt, gridMET and MPO inputs | Science owner / 3 |
| Caltrans context | CONDITIONAL PASS | T6 supports scale check. Resolve public vs planning scope | Data engineer / 2 |
| HPMS shares from public tables, counts or PeMS | BLOCKED | Obtain county × functional class paved DVMT and coverage history | Data engineer / 2 |
| County map context | PASS | One valid Census feature. Review projection and attribution | GIS reviewer / 5 |
| P1 mobile file inspection | PASS | 129 real records and process sums. Retain version and unit metadata | Data engineer / later P1 |
| Mobile contribution, observations, compliance and community allocation | BLOCKED | Need matched activity, model approvals, observations and spatial evidence for each respective claim | Science owner / beyond P0 |
| Redistribution or publication | BLOCKED | Confirm rights, document attribution and obtain authorization | Owner / 6 |

For stage 3 test exact key sets, units, factor conversion once, input finiteness, positive denominators, zero handling, share conservation, PM bounds, aggregation order and independent road-weighted totals. Keep source transcription fixtures separate from computed regressions. Use input rounding intervals for display comparisons and numeric tolerances only for computational precision. Preserve the Major incompatibility as an expected finding. No broad percentage pass rule.

Propose one-at-a-time checks for activity, weight, wet days, local silt and size ratio, holding other inputs fixed. For allocation transfer share between a named pair to keep the sum one. Expect linear activity response, weight elasticity 1.02, silt elasticity 0.91, decreasing mass with wet days, stable county mass under pure region redistribution, and a fine-only response to the profile ratio. Compare 0.837 vs 0.84 as a rounding scenario. No sensitivity engine was implemented.

These estimates imply no concentration, exposure, health risk, material loss, toxicity, official community inventory, endorsement or compliance finding. Software success is independent of this decision.
