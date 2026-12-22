-- Expected keys are independent of the observed dimensions.
WITH regions(basin,district) AS (VALUES ('MD','MOJ'),('MD','SC'),('SC','SC'),('SS','SC')),
roads(road) AS (VALUES ('Freeway'),('Major'),('Collector'),('Local')),
expected AS (
  SELECT * FROM regions CROSS JOIN roads CROSS JOIN (VALUES ('PM10'),('PM2.5')) p(pollutant)
), actual AS (
  SELECT basin,district,road,pollutant,count(*) AS copies,count(mass) AS populated
  FROM published_cell c
  CROSS JOIN LATERAL (VALUES ('PM10',c.pm10),('PM2.5',c.pm25)) p(pollutant,mass)
  WHERE dataset=:dataset GROUP BY basin,district,road,pollutant
), problems AS (
  SELECT basin,district,road,pollutant,
         CASE WHEN copies IS NULL THEN 'missing' WHEN e.road IS NULL THEN 'unexpected'
              WHEN copies>1 THEN 'duplicate' ELSE 'incomplete pair' END AS issue
  FROM expected e FULL JOIN actual a USING (basin,district,road,pollutant)
  WHERE copies IS NULL OR e.road IS NULL OR copies<>1 OR populated<>1
  UNION ALL
  SELECT basin,district,NULL,NULL,'region coverage'
  FROM regions e FULL JOIN (SELECT * FROM region_input WHERE dataset=:dataset) r USING (basin,district)
  WHERE e.basin IS NULL OR r.basin IS NULL
  UNION ALL
  SELECT NULL,NULL,road,NULL,'road coverage'
  FROM roads e FULL JOIN (SELECT * FROM road_input WHERE dataset=:dataset) r USING (road)
  WHERE e.road IS NULL OR r.road IS NULL
)
SELECT :dataset AS dataset, * FROM problems ORDER BY basin,district,road,pollutant,issue
