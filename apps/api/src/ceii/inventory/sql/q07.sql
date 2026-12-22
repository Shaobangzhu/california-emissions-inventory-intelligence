-- Row constraints protect scope, units, keys, numeric ranges and nested masses.
WITH residuals AS (
  SELECT r.basin,r.district,p.pollutant,sum(p.mass)-p.printed AS delta
  FROM region_input r JOIN published_cell x USING (dataset,basin,district)
  CROSS JOIN LATERAL (VALUES ('PM10',x.pm10,r.pm10),('PM2.5',x.pm25,r.pm25)) p(pollutant,mass,printed)
  WHERE r.dataset=:dataset GROUP BY r.basin,r.district,p.pollutant,p.printed
), findings AS (
  SELECT 'integrity' AS category,'dimension coverage' AS issue,'county' AS location,NULL::numeric AS delta
  WHERE (SELECT count(*) FROM road_input WHERE dataset=:dataset)<>4
     OR (SELECT count(*) FROM region_input WHERE dataset=:dataset)<>4
  UNION ALL
  SELECT 'integrity','share sum','county',NULL
  WHERE (SELECT sum(road_fraction) FROM road_input WHERE dataset=:dataset) IS DISTINCT FROM 1
     OR (SELECT sum(region_fraction) FROM region_input WHERE dataset=:dataset) IS DISTINCT FROM 1
  UNION ALL
  SELECT 'integrity','contradictory factor',road,NULL FROM published_cell
  WHERE dataset=:dataset GROUP BY road HAVING min(pm10_lb_per_million_vmt)<>max(pm10_lb_per_million_vmt)
  UNION ALL
  SELECT 'integrity','missing cell',r.basin||'/'||r.district||'/'||t.road,NULL
  FROM region_input r JOIN road_input t USING (dataset)
  LEFT JOIN published_cell x USING (dataset,basin,district,road)
  WHERE r.dataset=:dataset AND x.source_row IS NULL
  UNION ALL
  SELECT CASE WHEN abs(delta)<=0.025 THEN 'display precision' ELSE 'integrity' END,
         'published residual',basin||'/'||district||'/'||pollutant,delta
  FROM residuals WHERE delta<>0
  UNION ALL
  SELECT status,code,detail,NULL FROM validation_evidence
  WHERE dataset=:dataset AND status<>'pass'
)
SELECT :dataset AS dataset,* FROM findings ORDER BY category,issue,location
