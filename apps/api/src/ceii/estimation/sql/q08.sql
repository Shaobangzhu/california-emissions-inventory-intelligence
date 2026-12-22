-- One grouping level at a time. A null dimension means rolled up.
WITH totals AS (
 SELECT dataset,run,path,scenario,pollutant,basin,district,road,
        sum(annual_vmt_million) AS annual_vmt_million,sum(value) AS mass
 FROM calculated_cell
 CROSS JOIN LATERAL (VALUES ('PM10',pm10),('PM2.5',pm25)) p(pollutant,value)
 WHERE dataset=:dataset AND run=:run
 GROUP BY dataset,run,path,scenario,pollutant,
          GROUPING SETS ((basin,district,road),(basin,district),(road),())
), grouped AS (
 SELECT *,max(mass) FILTER (WHERE road IS NULL AND basin IS NULL)
          OVER (PARTITION BY dataset,run,path,scenario,pollutant) AS county_mass
 FROM totals
)
SELECT *, 'US short tons/year' AS unit,100*mass/nullif(county_mass,0) AS contribution_pct
FROM grouped ORDER BY path,scenario,pollutant,basin,district,road
