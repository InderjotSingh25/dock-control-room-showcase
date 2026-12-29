-- Latest known record of every station in the collected station lists
with raw as (
    select filename, unnest(data.stations) as s
    from read_json('../data/*/stations.json.gz', filename = true, union_by_name = true,
                   maximum_object_size = 100000000)
)
select s.station_id as station_id,
       {{ station_key('s.short_name') }} as station_key,
       s.name as station_name, s.lat as lat, s.lon as lng, s.capacity as capacity
from raw
qualify row_number() over (partition by s.station_id order by filename desc) = 1
