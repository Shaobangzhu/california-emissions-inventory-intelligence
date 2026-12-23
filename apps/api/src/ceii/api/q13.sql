-- Aggregate each of three cell series before bringing in the printed margin.
WITH cells AS (
 SELECT 'published cells' AS basis, NULL::text AS path, NULL::text AS scenario,
        basin,district,road, million_vmt_year*region_fraction*road_fraction AS activity,
        x.pm10_lb_per_million_vmt AS factor,x.pm10,x.pm25
 FROM published_cell x JOIN county_activity USING(dataset)
 JOIN region_input USING(dataset,basin,district) JOIN road_input USING(dataset,road)
 WHERE dataset=:dataset
 UNION ALL
 SELECT path,path,scenario,basin,district,road,annual_vmt_million,
        pm10_lb_per_million_vmt,pm10,pm25
 FROM calculated_cell WHERE dataset=:dataset AND run=:run AND scenario=:scenario
), margins AS (
 SELECT basis,path,scenario,basin,district,road,sum(activity) AS annual_vmt_million,
        CASE WHEN min(factor)=max(factor) THEN min(factor) END AS pm10_lb_per_million_vmt,
        sum(pm10) AS pm10,sum(pm25) AS pm25
 FROM cells
 GROUP BY basis,path,scenario,GROUPING SETS ((basin,district,road),(basin,district),(road),())
 UNION ALL
 SELECT 'printed totals',NULL,NULL,basin,district,NULL,
        sum(million_vmt_year*region_fraction),NULL,sum(pm10),sum(pm25)
 FROM region_input JOIN county_activity USING(dataset)
 WHERE dataset=:dataset GROUP BY GROUPING SETS ((basin,district),())
), sizes AS (
 SELECT basis,path,scenario,basin,district,road,annual_vmt_million,
        pm10_lb_per_million_vmt,p.*,
        CASE WHEN basin IS NULL THEN CASE WHEN road IS NULL THEN 'county' ELSE 'road' END
             WHEN road IS NULL THEN 'region' ELSE 'cell' END AS grain
 FROM margins CROSS JOIN LATERAL (VALUES ('PM10',pm10),('PM2.5',pm25)) p(pollutant,mass)
), ranked AS (
 SELECT *, sum(mass) OVER w AS county_mass,
        100*mass/nullif(sum(mass) OVER w,0) AS contribution_pct,
        100*annual_vmt_million/nullif(sum(annual_vmt_million) OVER w,0) AS activity_pct,
        rank() OVER (w ORDER BY mass DESC) AS ranking
 FROM sizes WINDOW w AS (PARTITION BY grain,basis,scenario,pollutant)
)
SELECT *, contribution_pct-activity_pct AS difference_points
FROM ranked WHERE grain=:grain ORDER BY basis,pollutant,ranking,basin,district,road
