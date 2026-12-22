# Scientific validation and exception policy

The historical [worksheet](../research/worksheet.py) and [transcription checks](../research/acceptance.py) remain independent. Run the [estimation acceptance script](../research/estimation_acceptance.py) after local load. It directly queries PostgreSQL, recomputes expected cell conversions with the rational profile 343/2286 and evaluates factors using logarithms and exponentials at 90 digits. It compares 16 factors at relative error below 1e-47, 64 baseline masses at absolute error below 1e-44 short tons/year, Q03 allocations, grouped Q08 totals, Q09 differences, Q11 responses and Q12 exception identities. SQL percentage checks allow 1e-12 percentage point for PostgreSQL division. Stored fact replay requires numeric equality. Tests use displayed benchmark precision separately. None of these computational checks is an accuracy threshold.

## Riverside comparison

All masses below are US short tons/year. Differences use calculated minus named reference. Magnitudes are absolute differences. Divide signed difference by that reference and multiply by 100. Keep the magnitude and report null with ZERO_REFERENCE when the denominator is zero.

| Basis | PM10 | PM2.5 | PM10 difference vs printed regional sum | PM2.5 difference vs printed regional sum |
|---|---:|---:|---:|---:|
| Printed regional sum | 8031.90 | 1205.14 | — | — |
| Published cell sum | 8031.92 | 1205.15 | +0.02 | +0.01 |
| Published factor | 8063.580330 | 1209.889787 | +31.680330 (+0.394431%) | +4.749787 (+0.394127%) |
| Engineering equation | 8063.441886 | 1209.869014 | +31.541886 (+0.392708%) | +4.729014 (+0.392404%) |

Against cell sums the two PM10 residuals are +31.660330 and +31.521886 and the PM2.5 residuals are +4.739787 and +4.719014. Changing the factor path changes PM10 by −0.138444 and PM2.5 by −0.020773. It cannot explain the full difference.

| Region | Printed PM10 | Published factor PM10 | Equation PM10 | Printed PM2.5 | Published factor PM2.5 | Equation PM2.5 |
|---|---:|---:|---:|---:|---:|---:|
| MD/MOJ | 188.92 | 161.271607 | 161.268838 | 28.35 | 24.197796 | 24.197380 |
| MD/SC | 134.65 | 161.271607 | 161.268838 | 20.20 | 24.197796 | 24.197380 |
| SC/SC | 6082.83 | 6128.321051 | 6128.215833 | 912.69 | 919.516238 | 919.500451 |
| SS/SC | 1625.50 | 1612.716066 | 1612.688377 | 243.90 | 241.977957 | 241.973803 |

MD/MOJ and MD/SC each receive 2% of traffic under the printed shares. Their published-factor PM10 residuals are −14.634974% and +19.770967%. Opposite signs partially cancel. The small county residual does not establish local agreement. No estimate is an observation.

## External rounding test

For the separate El Dorado LT/ED example on p. 33 use Table 13 Step 4 million annual VMT and Step 5 lb per million VMT. For positive operands $x,y$ and $h=0.005$, compare $[(x-h)(y-h)/2000,(x+h)(y+h)/2000]$ with $[z-h,z+h]$ for Step 6 result $z$. Sum product bounds for the total.

| Road | Activity | Factor | Product in PM10 short tons/year | Printed | Intersects |
|---|---:|---:|---:|---:|---|
| Freeway | 99.79 | 127.42 | 6.35762090 | 6.36 | Yes |
| Major | 244.94 | 253.91 | 31.09635770 | 31.01 | No |
| Collector | 54.43 | 253.91 | 6.91016065 | 6.91 | Yes |
| Local | 54.43 | 2063.83 | 56.16713345 | 56.17 | Yes |
| Sum | 453.59 | — | 100.53127270 | 100.45 | No |

Major spans 31.0951105875–31.0976048375 versus 31.005–31.015. The discrepancy survives the assumed rounding mechanism. Step 4 prints 453.60 total. Step 7 prints 15.05 PM2.5. Separate LT/ED totals from Tables 10 and 11 are 101.57 and 15.24. Cross-table precision caveats do not resolve the internal Major difference. The cause is unconfirmed. No LT/ED values enter Riverside.

## Decision rules

- A source mismatch, invalid input or unit, numerical conversion failure, failed invariant or inconsistent stored result stops processing. No partial approved status is written.
- VERIFIED describes an arithmetic, provenance or exact equality check. Inventory pass evidence remains in its original table. CONSISTENT_WITH_ROUNDING means overlapping display intervals. Four printed cells and a printed total allow 0.025 per region and 0.100 over four regions. This bound applies only to that comparison.
- DISCREPANCY preserves a nonzero residual without assigning cause. LIMITATION covers printed precision and method assumptions. UNRESOLVED carries the historical Table 13 issue and the affected total. Detection is a successful check. RESPONSE labels an intentional scenario change.
- Verification is computational. Original planning inputs, silt variability, independent measurements, rights and publication require separate review.
