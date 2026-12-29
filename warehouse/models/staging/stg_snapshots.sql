select station_id,
       cast(parse_filename(filename, true, 'system') as varchar) as file_name,
       cast(regexp_extract(parse_filename(filename), '^(\d+)', 1) as bigint) as snapshot_ts,
       try_cast(num_bikes_available as integer) as bikes,
       try_cast(num_ebikes_available as integer) as ebikes,
       try_cast(num_docks_available as integer) as docks,
       try_cast(is_installed as integer) as is_installed,
       try_cast(is_renting as integer) as is_renting,
       try_cast(is_returning as integer) as is_returning
from read_csv('../data/*/*.csv.gz', header = true, all_varchar = true,
              filename = true, union_by_name = true)
