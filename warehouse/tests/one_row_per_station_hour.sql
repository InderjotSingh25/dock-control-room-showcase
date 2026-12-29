select station_key, hour_start from {{ ref('fact_station_hour') }}
group by 1, 2 having count(*) > 1
