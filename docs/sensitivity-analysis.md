# Deterministic sensitivity experiments

Each case starts from the [printed inputs](emissions-methodology.md). Keep every other input fixed except the balancing share in a transfer. P denotes published_factor and E engineering_equation. Baseline PM10 / PM2.5 is 8063.580330 / 1209.889787 for P and 8063.441886 / 1209.869014 for E in US short tons/year. Two baseline executions serve 19 definitions and 28 nonbaseline executions (9 P, 19 E). The CLI accepts the family or exact ID. Unsupported path requests fail. No random sampling or distributional assumptions enter the experiment.

| Question | Path | Control and perturbation | Expected response |
|---|---|---|---|
| S01 How does travel scale mass? | P, E | 23400 to 21060 or 25740 million VMT/year | Linear, elasticity 1 |
| S02 How does fleet weight matter? | E | 2.8 to 2.52, 3.08 or historical 2.4 US tons/vehicle | Weight ratio raised to 1.02, elasticity 1.02. Historical weight alone cannot reconstruct another year |
| S03 How does silt affect all roads or Local alone? | E | All silt ×0.9 or ×1.1, or Local 0.84 to 0.756 or 0.924 g/m² | Silt ratio raised to 0.91. For Local only multiply the fractional change by its baseline mass share to get county fractional change |
| S04 How much does the rain term suppress mass? | E | 34.9 to 24.9 or 44.9 days/year | Ratio $(1460-P_{new})/(1460-P_{base})$. More wet days reduce modeled mass |
| S05 How sensitive is the fine portion? | P, E | Profile ratio 0.0686/0.4572 multiplied by 0.9 or 1.1, or rounded to 0.15 | Exploratory ratio scales only PM2.5 |
| S06 What if traffic moves across road classes? | P, E | Local 7% to 6% or 8%, Freeway 52% to 53% or 51% | Moving 234 million VMT toward the higher Local factor increases mass. One percentage point equals 14.286% of baseline Local activity |
| S07 What if traffic moves between MD regions? | P, E | MD/MOJ 2% to 1% or 3%, MD/SC 2% to 3% or 1% | The receiving region gains 50% and the donor loses 50%. Identical factors within road make the county change zero here. A regional factor contrast can change it |
| S08 How much does Local proxy precision matter? | E | 0.84 to 0.135 × 6.2 = 0.837 g/m² | Only Local changes. The proxy cannot establish CARB's original unrounded input |

## County results

US short tons/year, rounded after aggregation. Percent response applies to both sizes except S05 where PM10 is unchanged and the percentage refers to PM2.5. Values labeled minus and plus follow the named parameter, including the Local and MD/MOJ shares. Q11 provides the unrounded absolute, signed and relative changes.

| ID | Path | PM10 | PM2.5 | Response % |
|---|---|---:|---:|---:|
| S01_minus | P | 7257.222297 | 1088.900808 | -10.000000 |
| S01_minus | E | 7257.097697 | 1088.882113 | -10.000000 |
| S01_plus | P | 8869.938363 | 1330.878766 | 10.000000 |
| S01_plus | E | 8869.786075 | 1330.855916 | 10.000000 |
| S02_minus | E | 7241.821567 | 1086.590025 | -10.189449 |
| S02_plus | E | 8886.709818 | 1333.395218 | 10.209882 |
| S02_historical | E | 6890.246115 | 1033.838328 | -14.549566 |
| S03_all_minus | E | 7326.240039 | 1099.256489 | -9.142521 |
| S03_all_plus | E | 8794.027184 | 1319.488768 | 9.060465 |
| S03_local_minus | E | 7671.284532 | 1151.028257 | -4.863399 |
| S03_local_plus | E | 8452.079541 | 1268.181663 | 4.819749 |
| S04_minus | E | 8120.023472 | 1218.358727 | 0.701705 |
| S04_plus | E | 8006.860300 | 1201.379301 | -0.701705 |
| S05_minus | P | 8063.580330 | 1088.900808 | -10.000000 |
| S05_minus | E | 8063.441886 | 1088.882113 | -10.000000 |
| S05_plus | P | 8063.580330 | 1330.878766 | 10.000000 |
| S05_plus | E | 8063.441886 | 1330.855916 | 10.000000 |
| S05_rounded | P | 8063.580330 | 1209.537050 | -0.029155 |
| S05_rounded | E | 8063.441886 | 1209.516283 | -0.029155 |
| S06_minus | P | 7466.521140 | 1120.304790 | -7.404393 |
| S06_minus | E | 7466.393211 | 1120.285596 | -7.404390 |
| S06_plus | P | 8660.639520 | 1299.474784 | 7.404393 |
| S06_plus | E | 8660.490561 | 1299.452433 | 7.404390 |
| S07_minus | P | 8063.580330 | 1209.889787 | 0.000000 |
| S07_minus | E | 8063.441886 | 1209.869014 | 0.000000 |
| S07_plus | P | 8063.580330 | 1209.889787 | 0.000000 |
| S07_plus | E | 8063.441886 | 1209.869014 | 0.000000 |
| S08_proxy | E | 8049.499161 | 1207.776996 | -0.172913 |

S08 reduces Local PM10 factor by 17.024084 to 5220.312767 lb/million VMT. Local PM10 falls by 13.942725 to 4275.436156 and PM2.5 by 2.092019 to 641.502450 short tons/year. County changes in mass are identical. Relative effects differ because Local contributes about 53.20% of county mass.

The Table 5 factors already incorporate silt, weight and rain. Only the equation path varies them. At equal +10% perturbations the all-road weight response is +10.210%, travel +10% and all-road silt +9.060%. Elasticities are log derivatives. Finite responses need not be symmetric. The wet-day, percentage-point and precision experiments use different scales. These tests describe specified model responses only. There is no sampling basis for confidence intervals, measured uncertainty, forecasts or causal claims.
