select s.station_key, x.snapshot_ts,
       timezone('America/New_York', to_timestamp(x.snapshot_ts)) as snapshot_at,
       x.bikes, x.ebikes, x.docks,
       coalesce(x.is_installed = 1 and x.is_renting = 1 and x.bikes = 0, false) as is_empty,
       coalesce(x.is_installed = 1 and x.is_returning = 1 and x.docks = 0, false) as is_full
from {{ ref('stg_snapshots') }} x
join {{ ref('stg_stations') }} s using (station_id)
where s.station_key is not null
qualify row_number() over (partition by s.station_key, x.snapshot_ts order by x.station_id) = 1
