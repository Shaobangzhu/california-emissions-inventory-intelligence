WITH roads AS (
  SELECT dataset, road, road_fraction, sum(road_fraction) OVER () AS road_sum
  FROM road_input WHERE dataset=:dataset
), regions AS (
  SELECT dataset, basin, district, region_fraction, sum(region_fraction) OVER () AS region_sum
  FROM region_input WHERE dataset=:dataset
), allocation AS (
  SELECT c.dataset,c.year,c.geoid,b.basin,b.district,r.road,r.road_sum,b.region_sum,
         c.million_vmt_year, r.road_fraction,b.region_fraction,
         c.million_vmt_year*r.road_fraction*b.region_fraction AS allocated
  FROM county_activity c
  JOIN roads r ON c.dataset=r.dataset JOIN regions b ON c.dataset=b.dataset
)
SELECT *, 'million vehicle-miles/year' AS unit,
       sum(allocated) OVER (PARTITION BY road) AS road_vmt,
       sum(allocated) OVER (PARTITION BY basin,district) AS region_vmt,
       sum(allocated) OVER () AS county_vmt
FROM allocation ORDER BY basin,district,road
