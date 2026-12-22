-- Aggregate each grain before attaching one row per source.
WITH coverage AS (
  SELECT dataset, count(*) AS factors, count(pm10)+count(pm25) AS cell_values,
         array_agg(DISTINCT road ORDER BY road) AS roads,
         array_agg(DISTINCT basin||'/'||district ORDER BY basin||'/'||district) AS regions
  FROM published_cell WHERE dataset=:dataset GROUP BY dataset
)
SELECT d.dataset, c.year, c.geoid, c.county, d.edition, d.scope, d.contract,
       d.transformation, d.loaded_at, c.unit, x.roads, x.regions, x.factors, x.cell_values,
       ARRAY['PM10','PM2.5'] AS pollutants,
       (SELECT count(pm10)+count(pm25) FROM region_input WHERE dataset=d.dataset) AS totals,
       s.role, a.agency_name, a.path, a.version, a.sha256, a.parent,
       (SELECT status FROM validation_evidence
        WHERE dataset=d.dataset AND code='transcription') AS validation
FROM dataset_version d
JOIN county_activity c ON c.dataset=d.dataset
JOIN coverage x ON x.dataset=d.dataset
JOIN dataset_source s ON s.dataset=d.dataset
JOIN (SELECT *, registry->>'agency' AS agency_name FROM source_artifact) a ON a.artifact=s.artifact
WHERE d.dataset=:dataset
ORDER BY s.role
