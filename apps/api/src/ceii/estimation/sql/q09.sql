-- Compare baseline masses at shared grains. Never repeat printed totals by road.
WITH paired AS (
 SELECT c.dataset,c.run,c.path,c.basin,c.district,c.road,p.*
 FROM calculated_cell c JOIN published_cell x USING (dataset,basin,district,road)
 CROSS JOIN LATERAL (VALUES ('PM10',c.pm10,x.pm10),('PM2.5',c.pm25,x.pm25)) p(pollutant,mass,printed)
 WHERE c.dataset=:dataset AND c.run=:run AND c.scenario='baseline'
), grouped AS (
 SELECT dataset,run,path,pollutant,basin,district,road,sum(mass) AS calculated,
        sum(printed) AS reference,'published cells' AS basis
 FROM paired GROUP BY dataset,run,path,pollutant,
       GROUPING SETS ((basin,district,road),(basin,district),(road),())
), comparisons AS (
 SELECT * FROM grouped
 UNION ALL
 SELECT g.dataset,g.run,g.path,g.pollutant,g.basin,g.district,NULL,g.calculated,
        sum(CASE WHEN g.pollutant='PM10' THEN r.pm10 ELSE r.pm25 END),'printed totals'
 FROM grouped g JOIN region_input r ON g.dataset=r.dataset
   AND (g.basin IS NULL OR (g.basin,g.district)=(r.basin,r.district))
 WHERE g.road IS NULL
 GROUP BY g.dataset,g.run,g.path,g.pollutant,g.basin,g.district,g.calculated
)
SELECT *, 'baseline' AS scenario,'US short tons/year' AS unit,calculated-reference AS signed,
       abs(calculated-reference) AS absolute,100*(calculated-reference)/nullif(reference,0) AS relative_pct,
       reference=0 AS zero_reference
FROM comparisons ORDER BY path,pollutant,basis,basin,district,road
