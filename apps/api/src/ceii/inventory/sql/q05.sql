-- The runner requires an empty Q02 result before any mass report.
WITH cells AS (
  SELECT dataset,sum(pm10) AS pm10,sum(pm25) AS pm25
  FROM published_cell WHERE dataset=:dataset GROUP BY dataset HAVING count(*)=16
), totals AS (
  SELECT dataset,sum(pm10) AS pm10,sum(pm25) AS pm25
  FROM region_input WHERE dataset=:dataset GROUP BY dataset HAVING count(*)=4
), paired AS (
  SELECT c.dataset,c.year,c.geoid,c.county,c.unit,p.*,cell_sum-printed AS delta
  FROM cells x JOIN totals t ON x.dataset=t.dataset
  JOIN county_activity c ON c.dataset=x.dataset
  CROSS JOIN LATERAL (VALUES ('PM10',x.pm10,t.pm10),('PM2.5',x.pm25,t.pm25)) p(pollutant,cell_sum,printed)
)
SELECT *,abs(delta) AS absolute,100.0*delta/nullif(printed,0) AS relative_pct,
       CASE WHEN printed=0 THEN 'zero reference' WHEN delta=0 THEN 'exact'
            ELSE 'different displayed sums, inspect Q04' END AS status
FROM paired ORDER BY pollutant
