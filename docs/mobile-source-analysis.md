# EMFAC annual particulate inventory

The [reviewed export description](../research/scientific-data-feasibility.md#mobile-source-compatibility) and [registry](../data/manifest.json) identify the original CARB EMFAC2021 v1.0.2 on-road annual inventory. Only the existing local download is used. Coverage is Riverside County, 2023, all EMFAC202X categories and fuels, aggregate model year and speed. The 105,988-byte file has SHA-256 `69204503a5ef4effe80c9ea140a17529cb4ed538bb338fcafe6a75d5a4671ee3`. The first ten metadata lines and line 12 header distinguish annual miles and tons from rates. The script verifies the exact registry entry, bytes, header, 68 columns, 129 unique category/fuel pairs and 52 categories. Diesel, electricity, natural gas, gasoline and plug-in hybrid cover 48, 35, 29, 13 and 4 rows. Omitted pairs remain unknown. No row is dropped for zero VMT or a vehicle label.

## Reproduction

```sh
python3 -m unittest discover -s research
python3 research/mobile_acceptance.py
python3 research/mobile.py
```

The first command uses synthetic fixtures for mobile tests. The two real commands need the registered local original. The acceptance script uses positional CSV columns and exact rational arithmetic to independently recompute every process mass and percentage, then validates the saved result. Percentage differences must be below 1e-70 percentage points against the 80-digit calculation. There is no independent observational control total. The independent totals here come from direct addition of the original export columns.

The versioned JSON in ignored `data/processed/mobile-1-<source SHA-256>.json` records schema version, source, year, season, GEOID, unit, rights flag and 116 ordered rows. The unique key is pollutant, grain and name within a version. Each row has mass, county_total and county_pct. Decimal quantities are strings. A zero denominator yields null. A conflicting file stops replay. Change the schema version for a revised processing contract. No API reads the file. Rights remain unresolved, so no mobile routes or combined county total are offered.

## Verified process results

Annual modeled tons/year as labeled in the source. Percentages divide each process by the county TOTAL for the same particle size. Display rounding follows aggregation. Process labels follow the reviewed feasibility evidence and the actual 2021 columns. The later output guide supplies terminology only.

| Process | PM10 | % | PM2.5 | % |
|---|---:|---:|---:|---:|
| RUNEX running exhaust | 88.809050 | 14.116910 | 83.971350 | 32.987308 |
| IDLEX idle exhaust | 0.783657 | 0.124568 | 0.749210 | 0.294320 |
| STREX start exhaust | 4.885060 | 0.776519 | 4.493421 | 1.765196 |
| TOTEX exhaust subtotal | 94.477766 | 15.017997 | 89.213981 | 35.046823 |
| PMTW tire wear | 217.741580 | 34.611768 | 54.435395 | 21.384402 |
| PMBW brake wear | 316.877618 | 50.370235 | 110.907166 | 43.568775 |
| Combined tire and brake wear | 534.619198 | 84.982003 | 165.342561 | 64.953177 |
| TOTAL | 629.096964 | 100 | 254.556542 | 100 |

For every row and size, absolute errors in RUNEX + IDLEX + STREX versus TOTEX and TOTEX + PMTW + PMBW versus TOTAL were each below 1e-10 tons/year. Never include exhaust twice. Wear and exhaust subtotals overlap their components. The code also checks nonnegative finite values, nested size fractions and zero exhaust in all 35 electricity rows. The two PTO rows retain reported zero wear pending applicability review.

| Fuel | PM10 TOTAL | County % | PM2.5 TOTAL | County % |
|---|---:|---:|---:|---:|
| Gasoline | 350.011476 | 55.637127 | 125.141226 | 49.160483 |
| Diesel | 263.558331 | 41.894707 | 124.515540 | 48.914689 |
| Natural Gas | 5.694893 | 0.905249 | 1.911020 | 0.750725 |
| Electricity | 5.374307 | 0.854289 | 1.534566 | 0.602839 |
| Plug-in Hybrid | 4.457957 | 0.708628 | 1.454190 | 0.571264 |

LDA had the largest category total for both sizes, 170.841053 tons/year PM10 (27.156553%) and 60.589599 PM2.5 (23.802020%). LDT2 ranked second for PM10 (12.208281%) and T7 NNOOS Class 8 for PM2.5 (11.877914%). Category and fuel are alternative partitions of the same fleet. Electricity rows still contribute tire and brake wear. Composition and activity confound fuel comparisons. No causal or compliance inference follows.

Entrained paved road dust is separate. The public EMFAC annual travel of 19,906.683419 million miles, Caltrans annualized 21,241.85755 and Section 7.9 planning activity of 23,400 have different coverage. Exact planning adjustments, regional allocation and compatibility remain unverified. Keep the original dust inputs and avoid cross-source shares, spatial allocation, additional model versions and off-model adjustments.
