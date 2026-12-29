"""Fix the station type labels, then export the data for the 3D view."""
import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent / "trip_data"
con = duckdb.connect(str(ROOT / "warehouse.duckdb"))

# 1. Clear rules instead of forced clusters. am = (arrivals - departures) / all activity
con.execute("""UPDATE station_segment SET station_type = CASE
    WHEN moves < 500 THEN 'Low traffic'
    WHEN weekend_share >= 0.35 THEN 'Leisure'
    WHEN am >= 0.04 THEN 'Morning sink'
    WHEN am <= -0.04 THEN 'Morning source'
    ELSE 'Balanced' END""")
print("Station types:")
for name, n in con.execute("""SELECT station_type, count(*) FROM station_segment
                              GROUP BY 1 ORDER BY 2 DESC""").fetchall():
    print(f"  {name:<16}{n:>6,}")

# 2. Busiest weekday of the test month
day = con.execute("""SELECT hour_start::date AS d FROM fact_station_hour
    WHERE hour_start >= TIMESTAMP '2026-11-01' AND hour_start < TIMESTAMP '2026-12-01'
      AND isodow(hour_start) <= 5
    GROUP BY 1 ORDER BY sum(departures) DESC, 1 LIMIT 1""").fetchone()[0]

stations = {}
for key, name, lat, lng, cap, kind in con.execute("""
        SELECT d.station_key, d.station_name, d.lat, d.lng, d.capacity, s.station_type
        FROM dim_station d LEFT JOIN station_segment s USING (station_key)
        WHERE d.lat IS NOT NULL AND d.lng IS NOT NULL ORDER BY 1""").fetchall():
    stations[key] = {"id": key, "name": name, "lat": round(lat, 6), "lng": round(lng, 6),
                     "cap": cap, "type": kind, "dep": [0] * 24, "arr": [0] * 24,
                     "pred": [None] * 24, "now": None}

active = set()
for key, h, dep, arr in con.execute("""SELECT station_key, hour(hour_start), departures, arrivals
        FROM fact_station_hour WHERE hour_start::date = ?""", [day]).fetchall():
    if key in stations:
        stations[key]["dep"][h], stations[key]["arr"][h] = dep, arr
        active.add(key)
for key, h, p in con.execute("""SELECT station_key, hour(hour_start), predicted
        FROM forecast_test WHERE hour_start::date = ?""", [day]).fetchall():
    if key in stations:
        stations[key]["pred"][h] = round(p, 2)
# Latest real bikes and free docks from your snapshots
for key, bikes, docks in con.execute("""SELECT station_key, bikes, docks FROM fact_snapshot
        QUALIFY row_number() OVER (PARTITION BY station_key
                                   ORDER BY snapshot_ts DESC) = 1""").fetchall():
    if key in stations:
        stations[key]["now"] = {"bikes": bikes, "docks": docks}

out = {"day": str(day), "stations": [s for k, s in stations.items() if k in active]}
path = ROOT / "city.json"
path.write_text(json.dumps(out, separators=(",", ":"), allow_nan=False, default=float), encoding="utf-8")
print(f"\nDay used: {day}  Stations: {len(out['stations']):,}")
print(f"Saved {path}  ({path.stat().st_size / 1024:,.0f} KB)")
