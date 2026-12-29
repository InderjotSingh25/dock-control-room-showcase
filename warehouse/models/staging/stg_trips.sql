select ride_id, rideable_type, member_casual, started_at, ended_at, duration_s,
       {{ station_key('start_station_id') }} as start_key,
       {{ station_key('end_station_id') }} as end_key,
       start_station_name, end_station_name,
       start_lat, start_lng, end_lat, end_lng
from read_parquet('../trip_data/clean/*.parquet')
