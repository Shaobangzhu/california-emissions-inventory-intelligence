<img src="apps/web/src/ceii-logo.svg" alt="CEII" width="94">

# California Emissions Inventory Intelligence

**Riverside County, CA · 2023** &nbsp; [Explore the 3D map](https://13.184.127.99/) · [Compare road types](https://13.184.127.99/road-dust) · [Review the data checks](https://13.184.127.99/checks)

I estimated paved road dust emissions using CARB’s published factors in Python and checked the results by region in PostgreSQL.

## Why do local roads account for over half of road dust PM₁₀?

[![Local roads account for 7% of assigned vehicle miles and 53.2% of modeled PM₁₀ emissions from paved road dust in Riverside County.](docs/images/local-road-dust.svg)](docs/emissions-methodology.md)

The model assigns local roads a higher [silt loading](docs/sensitivity-analysis.md#county-results), so each vehicle mile produces more estimated dust.

**Why check each region?** The county PM₁₀ estimate was **0.39% above** the sum of CARB’s regional totals. [Regional differences of −14.63% and +19.77%](docs/scientific-validation.md#riverside-comparison) partly canceled out.

## What did six South Coast AQMD monitors measure?

[![ArcGIS 3D view of six Riverside County monitors with annual PM₁₀ readings and modeled Santa Ana winds.](docs/images/ceii-santa-ana.webp)](https://13.184.127.99/)

**Mecca** had the highest annual mean PM₁₀ (**44.0 µg/m³**). **Lake Elsinore** ranked sixth by annual mean but [second by peak daily average](https://13.184.127.99/?metric=peak).

The ArcGIS map pairs annual readings from all sources with [NOAA’s modeled Santa Ana winds](docs/santa-ana.md) for one hour on October 30. It does not simulate dispersion or attribute readings to road dust.

[Sources](data/README.md) · [Calculation method](docs/emissions-methodology.md) · [SQL checks](docs/sql-analytics.md#estimation-reports) · [Reproduce the analysis](docs/development.md)

_Independent research project. No agency affiliation or endorsement._
