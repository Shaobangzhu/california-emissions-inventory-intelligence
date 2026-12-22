WITH totals AS (
 SELECT dataset,run,path,scenario,pollutant,sum(value) AS mass
 FROM calculated_cell
 CROSS JOIN LATERAL (VALUES ('PM10',pm10),('PM2.5',pm25)) p(pollutant,value)
 WHERE dataset=:dataset AND run=:run
 GROUP BY dataset,run,path,scenario,pollutant
)
SELECT s.*,t.pollutant,b.scenario AS baseline,'US short tons/year' AS unit,
       modified-original AS parameter_delta,abs(modified-original) AS parameter_absolute,
       100*(modified-original)/nullif(original,0) AS parameter_pct,
       s.path='engineering_equation' OR left(s.scenario,3) IN ('S01','S05','S06','S07') AS applicable,
       b.mass AS reference,t.mass AS mass,t.mass-b.mass AS signed,abs(t.mass-b.mass) AS absolute,
       100*(t.mass-b.mass)/nullif(b.mass,0) AS relative_pct,b.mass=0 AS zero_reference
FROM calculation_scenario s JOIN totals t USING (dataset,run,path,scenario)
JOIN totals b ON b.dataset=t.dataset AND b.run=t.run AND b.path=t.path
              AND b.pollutant=t.pollutant AND b.scenario='baseline'
WHERE s.scenario<>'baseline' ORDER BY s.path,s.scenario,t.pollutant
