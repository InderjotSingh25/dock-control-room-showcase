-- Every station seen in trips or in the current station list
with seen as (
    select start_key as station_key, arg_max(start_station_name, started_at) as station_name,
           avg(start_lat) as lat, avg(start_lng) as lng
    from {{ ref('stg_trips') }} group by 1
),
ends as (
    select end_key as station_key, arg_max(end_station_name, ended_at) as station_name,
           avg(end_lat) as lat, avg(end_lng) as lng
    from {{ ref('stg_trips') }} where end_key is not null group by 1
),
live as (
    select * from {{ ref('stg_stations') }}
    where station_key is not null
    qualify row_number() over (partition by station_key order by station_id) = 1
),
keys as (
    select station_key from seen
    union select station_key from ends
    union select station_key from live
)
select k.station_key,
       coalesce(l.station_name, s.station_name, e.station_name) as station_name,
       coalesce(l.lat, s.lat, e.lat) as lat,
       coalesce(l.lng, s.lng, e.lng) as lng,
       l.capacity,
       l.station_key is not null as in_current_list
from keys k
left join seen s using (station_key)
left join ends e using (station_key)
left join live l using (station_key)
