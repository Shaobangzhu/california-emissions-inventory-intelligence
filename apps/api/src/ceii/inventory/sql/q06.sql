WITH masses AS (
  SELECT c.dataset,c.geoid,c.year,c.unit,r.road,r.road_fraction,p.pollutant,sum(p.value) AS mass
  FROM published_cell x JOIN road_input r USING (dataset,road)
  JOIN county_activity c ON c.dataset=x.dataset
  CROSS JOIN LATERAL (VALUES ('PM10',x.pm10),('PM2.5',x.pm25)) p(pollutant,value)
  WHERE c.dataset=:dataset
  GROUP BY c.dataset,c.geoid,c.year,c.unit,r.road,r.road_fraction,p.pollutant
), shares AS (
  SELECT *,100.0*mass/nullif(sum(mass) OVER w,0) AS contribution_pct,
         rank() OVER (w ORDER BY mass DESC) AS ranking
  FROM masses WINDOW w AS (PARTITION BY dataset,geoid,year,pollutant,unit)
)
SELECT *, contribution_pct-100*road_fraction AS difference_points
FROM shares ORDER BY pollutant,ranking,road
