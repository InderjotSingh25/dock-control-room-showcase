with bounds as (
    select min(hour_start)::date as first_day, max(hour_start)::date as last_day
    from {{ ref('fact_station_hour') }}
),
days as (
    select unnest(generate_series(first_day,
                  greatest(last_day, current_date), interval 1 day))::date as date
    from bounds
)
select date, year(date) as year, month(date) as month, monthname(date) as month_name,
       dayname(date) as day_name, isodow(date) as day_of_week,
       isodow(date) >= 6 as is_weekend
from days
