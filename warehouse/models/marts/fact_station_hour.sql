with moves as (
    select start_key as station_key, date_trunc('hour', started_at) as hour_start,
           count(*) as departures, 0 as arrivals,
           count(*) filter (where rideable_type = 'electric_bike') as ebike_departures,
           count(*) filter (where member_casual = 'member') as member_departures
    from {{ ref('stg_trips') }}
    group by 1, 2
    union all
    select end_key, date_trunc('hour', ended_at), 0, count(*), 0, 0
    from {{ ref('stg_trips') }}
    where end_key is not null
    group by 1, 2
)
select station_key, hour_start,
       sum(departures)::integer as departures,
       sum(arrivals)::integer as arrivals,
       (sum(arrivals) - sum(departures))::integer as net_flow,
       sum(ebike_departures)::integer as ebike_departures,
       sum(member_departures)::integer as member_departures
from moves
group by 1, 2
