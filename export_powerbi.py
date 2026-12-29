"""Export compact tables for the Power BI report pages."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent / "trip_data"
OUT = ROOT / "powerbi"
OUT.mkdir(exist_ok=True)
con = duckdb.connect(str(ROOT / "warehouse.duckdb"), read_only=True)

TABLES = {
    "Station": """SELECT d.station_key, d.station_name, d.lat, d.lng, d.capacity,
                         coalesce(s.station_type, 'Unclassified') AS station_type
                  FROM dim_station d LEFT JOIN station_segment s USING (station_key)""",
    "Demand": """SELECT station_key, date_trunc('month', hour_start)::date AS month_start,
                        CASE WHEN isodow(hour_start) >= 6 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
                        hour(hour_start) AS hour,
                        sum(departures)::BIGINT AS departures, sum(arrivals)::BIGINT AS arrivals
                 FROM fact_station_hour
                 WHERE hour_start >= TIMESTAMP '2024-12-01' AND hour_start < TIMESTAMP '2026-12-01'
                 GROUP BY 1, 2, 3, 4""",
    "Daily": """WITH t AS (SELECT hour_start::date AS date, sum(departures)::BIGINT AS rides
                           FROM fact_station_hour GROUP BY 1),
                     w AS (SELECT hour_start::date AS date, avg(temperature_c) AS temperature_c,
                                  sum(precipitation_mm) AS rain_mm
                           FROM fact_weather_hour GROUP BY 1)
                SELECT t.date, t.rides, w.temperature_c, w.rain_mm
                FROM t LEFT JOIN w USING (date)
                WHERE t.date >= DATE '2024-12-01' AND t.date < DATE '2026-12-01'""",
    "ForecastScore": "SELECT method, mae FROM forecast_scores",
}
for name, sql in TABLES.items():
    path = OUT / f"{name}.parquet"
    con.execute(f"COPY ({sql}) TO '{path.as_posix()}' (FORMAT parquet)")
    rows = con.execute(f"SELECT count(*) FROM '{path.as_posix()}'").fetchone()[0]
    print(f"{name:<14}{rows:>12,} rows")
print(f"\nSaved in {OUT}")
