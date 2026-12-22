# Entrained paved road dust calculation contract

## Scope and provenance

CEII estimates annual uncontrolled primary PM10 and PM2.5 from traffic resuspending loose material on paved roads. This area source benchmark applies only to Riverside County, California (06065), calendar 2023. It excludes construction, exhaust, tire and brake wear, controls, atmospheric transformation and exposure. No agency endorsement or regulatory use is implied.

The [CARB register](https://ww2.arb.ca.gov/area-source-inventory-methodologies) and [category page](https://ww2.arb.ca.gov/resources/documents/miscellaneous-processes-paved-road-dust-paved-entrained-road-dust) identify the [September 2026 Section 7.9 edition](https://ww2.arb.ca.gov/sites/default/files/2026-09/CARB%20Entrained%20Paved%20Road%20Dust%20Methodology%202026_0.pdf). The [source registry](../data/README.md) describes the pinned PDF, pilot and context extracts, page mapping and hashes. Use only the explicitly selected, matching PostgreSQL candidate. Printed masses enter reconciliation after calculation.

| Quantity | Reviewed input and dimension | Section 7.9 |
|---|---|---|
| Road order | Freeway, Major, Collector, Local | T1 p. 6 |
| Annual county activity and shares | 23,400 million vehicle-miles/year and 0.52, 0.28, 0.13, 0.07 | T2 p. 7, 2022 HPMS splits |
| Region shares | MD/MOJ 0.02, MD/SC 0.02, SC/SC 0.76, SS/SC 0.20 | T3 pp. 10–11 |
| Silt loading | 0.015, 0.08, 0.08, 0.84 g/m² | T4 p. 13 |
| Adjusted PM10 factors | 134.36, 616.36, 616.36, 5237.43 lb/million VMT, each region | T5 pp. 14–15 |
| Mean weight | 2.8 US short tons per vehicle, statewide | T6 p. 16 |
| Wet days | 34.9 days/year, county mean, 2013–2023 | T7 p. 18 |
| PM10 multiplier and annual period | 0.0022 lb/VMT and 365 days | p. 5 |
| Profile 471 | 0.4572 PM10 and 0.0686 PM2.5 as fractions of total PM | T8 p. 20 |

## Allocation and mass

For county annual travel $V$ in millions of vehicle-miles, road share $r_i$ and region share $g_j$, use $A_{ij}=V r_i g_j$. Require two independent unit sums and all 16 unique keys. Road and region margins equal $V r_i$ and $V g_j$. The allocation assumes common roadway shares across regions. No areas or inferred hidden shares enter the model.

**Published factor** uses each cell's Table 5 value $F_{ij}$ unchanged. **Engineering equation** uses the empirical relationship on p. 5, with the daily correction in [US EPA AP-42 13.2.1, January 2011](https://www.epa.gov/sites/default/files/2020-10/documents/13.2.1_paved_roads.pdf), pp. 4–5. Use the numerical values of silt $s_i$ and weight $W$ in the specified empirical units. Changing their units would change the calibration.

$$
E_{10,i}=k s_i^{0.91} W^{1.02}\left(1-\frac{P}{4N}\right),\qquad F_{ij}=10^6 E_{10,i}.
$$

Here $P$ counts wet days on average (at least 0.01 inch at a qualifying site) and $N$ is the averaging period in days. The correction is dimensionless. The adjusted factor in lb per vehicle-mile converts once to lb per million vehicle-miles. One million VMT represents 1,000,000 vehicle-miles. Annual pounds are $A_{ij} F_{ij}$. One US short ton is 2,000 pounds.

$$
M_{10,ij}=\frac{A_{ij} F_{ij}}{2000},\qquad
M_{2.5,ij}=M_{10,ij}\frac{f_{2.5}}{f_{10}}.
$$

Both results are US short tons/year. Annual activity already covers the year. Never apply another day multiplier or another wet-day correction. PM2.5 is a nested, modeled portion of PM10. The ratio is approximately 0.150043744532. Sum each size separately over disjoint cells of one run, path and scenario. Divide road mass by county mass and multiply by 100 for percent contribution. A zero denominator gives an undefined percentage.

## MD/MOJ Freeway example

$23400×0.52×0.02=243.36$ million VMT/year. Road and region margins are 12,168 and 468 million respectively. With Table 5, $243.36×134.36=32697.8496$ lb/year gives 16.3489248 PM10 and 2.453053896 PM2.5 short tons/year.

Using the equation, the silt and weight terms are about 0.021889863113 and 2.858256448462. The dry factor is 0.000137647053277 lb/VMT. Multiply by 0.976095890411 for rain to get 0.000134356723031 lb/VMT or 134.356723031 lb/million VMT. The same activity gives 32,697.052117 lb/year, 16.348526058 PM10 and 2.452994067 PM2.5 short tons/year. The separate T10 and T11 entries are 19.21 and 2.88.

## Numerical and interpretation boundaries

[Domain constants](../apps/api/src/ceii/estimation/domain.py) are versioned with engine prd-1, contract riverside-1 and policy decimal50-even-1. Decimal strings and integers only. Use fresh 50-significant-digit contexts, round half even and test exact input share sums at 110 digits. Noninteger powers are approximate. Aggregate before formatting. Store full NUMERIC without scale coercion and serialize Decimal strings, preserving source precision separately. Display computed masses and percentages typically at six decimals, references at printed precision. The numerical invariant bound is $10^{-42}\max(1,|a|,|b|)$, distinct from display intervals and scientific judgment. See [validation](scientific-validation.md).

Finite engineering guards bound activity and published factors at $10^9$ in their input units, weight at 1,000, silt at 10,000, multiplier and fractions at one, decimal coefficients at 50 digits and exponents from −100 to 14. Weight, multiplier and PM10 denominator must be positive. Require $0≤P≤N=365$ and $0≤f_{2.5}≤f_{10}≤1$. Synthetic zero activity is allowed only in the pure domain. These computational limits do not establish physical applicability.

CARB pp. 31–36 describe equilibrium silt assumptions and revisions. Forty-two samples from 1995–97 have limited representativeness. The Local value is a scaled proxy. Freeway silt is below the AP-42 test range starting at 0.03 g/m². This extrapolation, statewide fleet weight, county rain averaging and transfer of a size profile to all roads limit interpretation. Neither the 2022 road mix nor rounded regional fractions identify true 2023 local travel. Unknown upstream precision precludes exact reconstruction. See [sensitivity](sensitivity-analysis.md).
