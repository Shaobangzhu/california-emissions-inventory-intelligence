WITH cells AS (
  SELECT dataset,basin,district,sum(pm10) AS pm10,sum(pm25) AS pm25
  FROM published_cell WHERE dataset=:dataset GROUP BY dataset,basin,district
), paired AS (
  SELECT c.dataset,c.year,c.geoid,c.unit,r.basin,r.district,p.*,cell_sum-printed AS delta
  FROM cells x JOIN region_input r USING (dataset,basin,district)
  JOIN county_activity c ON c.dataset=r.dataset
  CROSS JOIN LATERAL (VALUES ('PM10',x.pm10,r.pm10),('PM2.5',x.pm25,r.pm25)) p(pollutant,cell_sum,printed)
)
SELECT *,abs(delta) AS absolute,100.0*delta/nullif(printed,0) AS relative_pct,
       CASE WHEN printed=0 THEN 'zero reference' WHEN delta=0 THEN 'exact'
            WHEN abs(delta)<=0.025 THEN 'within display bound' ELSE 'investigate' END AS status
FROM paired ORDER BY basin,district,pollutant
