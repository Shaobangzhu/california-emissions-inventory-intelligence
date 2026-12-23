# Riverside inventory analytics

Read [the API contract](api.md) alongside the accepted [equations](emissions-methodology.md), [scientific exceptions](scientific-validation.md) and [experiments](sensitivity-analysis.md). All values are modeled or reference estimates of uncontrolled primary entrained paved road dust. The scope is Riverside County, California, 06065, calendar 2023. No trend, comparison across counties, measured emissions, ambient concentration, exposure or compliance inference is supported.

## Choosing a series

| Basis | Interpretation | Valid grains |
|---|---|---|
| published cells | Agency Tables 10 and 11, sum of displayed road cells | Cell reference, road, region, county |
| printed totals | Agency regional totals, summed independently for the county | Region and county |
| published_factor | CEII reconstruction using Table 5 PM10 factors | Cell, road, region, county |
| engineering_equation | CEII estimate using the reviewed empirical equation | Cell, road, region, county |

Source rows have null path and scenario. CEII mass is stored per run, path, scenario, basin, district and road. The API unpivots the paired masses. Choose one grain, basis, path, scenario and pollutant before summing disjoint rows. Never sum PM10 and PM2.5. PM2.5 is included in PM10. Sum only the same key space across disjoint regions or roads. Null rolled-up dimensions identify margins. A null factor indicates no single applicable value.

Activity is million vehicle-miles traveled per year, allocated with both road and regional fractions. Agency series use the allocation implied by the printed shares. Calculated series use persisted activity. Activity repeats across particle sizes and comparison bases. Use one county value. The PM10 factor in lb per million VMT remains a PM10 factor even on a fine-particle row. Annual mass is US short tons/year. Missing or suppressed source tokens block validation. Reported zero remains numeric.

## Denominators

The full county mass within a series and particle size is the denominator for contribution_pct. Activity_pct uses the corresponding total activity. Difference_points subtracts the activity percentage from the mass percentage. Ranking counts strictly greater masses plus one. Ties share rank. Query filters preserve these denominators and ranks. A zero county mass produces null contribution and difference points.

Comparisons return the value from value_basis against one explicit reference (basis) at the same grain. The calculated field holds either a CEII baseline or the sum of published cells. For the latter comparison with printed totals, absolute nonzero differences up to 0.025 per region or 0.100 countywide are compatible with display rounding. Those bounds never apply to CEII residuals. Subtract reference from calculated for signed, take the magnitude for absolute and use 100 × signed / reference for relative_pct. A zero reference gives null relative_pct, zero_reference true and ZERO_REFERENCE. Factor differences use equation minus published. Region comparisons preserve both basin and district. MD/MOJ and MD/SC share a rounded 2% allocation but have different printed masses. Opposing residuals can cancel. Inspect both before drawing conclusions from the county comparison.

Sensitivity uses the same formulas with variant mass and same-run, same-path, same-size baseline as reference. The 28 variants give 56 responses. Original and modified inputs use parameter_unit. A RESPONSE is an intentional experiment, including a possible zero change. No runtime simulation, forecast, probability interval or measured uncertainty is implied.

VERIFIED describes a computational check or equality. CONSISTENT_WITH_ROUNDING describes interval compatibility only. DISCREPANCY preserves residuals without causal attribution. LIMITATION and UNRESOLVED require separate interpretation. The LT/ED Major and total findings concern the external El Dorado example only. Neither contributes to Riverside estimates.

## Precision and validation

PostgreSQL NUMERIC preserves additive margins and stored scale. Decimal values travel as strings. Keep source display precision in the immutable archive. Compare additive results exactly against independent stored-cell sums. Allow less than 1e-12 percentage points for SQL division versus high-precision Decimal. Use the documented display precision only for independent reviewed targets. Publication rights and the scientific assessment remain separate from this computational gate.
