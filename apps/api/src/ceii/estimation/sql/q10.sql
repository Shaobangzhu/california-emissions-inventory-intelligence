WITH factors AS (
 SELECT c.dataset,c.run,c.path,c.scenario,c.basin,c.district,c.road,
        x.pm10_lb_per_million_vmt AS published,c.pm10_lb_per_million_vmt AS equation
 FROM calculated_cell c JOIN published_cell x USING (dataset,basin,district,road)
 WHERE c.dataset=:dataset AND c.run=:run AND c.path='engineering_equation' AND c.scenario='baseline'
)
SELECT *, 'lb PM10/million VMT' AS unit,equation-published AS signed,
       abs(equation-published) AS absolute,100*(equation-published)/nullif(published,0) AS relative_pct,
       published=0 AS zero_reference
FROM factors ORDER BY basin,district,road
