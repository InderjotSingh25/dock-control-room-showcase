-- One row per local hour (the autumn clock change can repeat an hour)
select cast("time" as timestamp) as hour_start,
       avg(temperature_2m) as temperature_c,
       sum(precipitation) as precipitation_mm,
       sum(snowfall) as snowfall_cm,
       avg(wind_speed_10m) as wind_kmh
from read_csv('../trip_data/weather.csv', header = true)
group by 1
