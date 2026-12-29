-- Fails if any ride was lost or counted twice
with a as (select count(*) as trips, count(end_key) as ended from {{ ref('fact_trip') }}),
b as (select sum(departures) as dep, sum(arrivals) as arr from {{ ref('fact_station_hour') }})
select * from a, b where trips <> dep or ended <> arr
