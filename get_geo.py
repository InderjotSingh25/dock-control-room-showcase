"""Get coastline, Midtown buildings and the day's busiest routes for the 3D view."""
import json, os, urllib.parse, urllib.request
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent / "trip_data"
API = "https://data.cityofnewyork.us/resource/"
BOX = "within_box(the_geom, 40.766, -73.996, 40.744, -73.968)"   # Midtown


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "dock-control-room"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["features"]


def outer_rings(geometry):
    polys = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        polys = [polys]
    return [p[0] for p in polys]


def thin(ring, most, digits):
    step = max(1, len(ring) // most)
    pts = [[round(x, digits), round(y, digits)] for x, y, *_ in ring[::step]]
    return [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]


coast_url = os.environ.get("COAST_URL") or API + "gthc-hcne.geojson"
build_url = os.environ.get("BUILD_URL") or API + "5zhs-2jue.geojson?" + urllib.parse.urlencode(
    {"$where": BOX, "$limit": 50000})

print("Downloading coastline...", flush=True)
coast = [thin(r, 600, 4) for f in fetch(coast_url) for r in outer_rings(f["geometry"])
         if len(r) > 40]                       # skips tiny islets

print("Downloading Midtown buildings...", flush=True)
buildings = []
for f in fetch(build_url):
    p = f["properties"]
    height = p.get("height_roof") or p.get("heightroof")
    if height and f.get("geometry"):
        metres = round(float(height) * 0.3048, 1)          # source is in feet
        buildings += [[metres, thin(r, 24, 5)] for r in outer_rings(f["geometry"])]
if not coast or not buildings:
    raise SystemExit(f"Got {len(coast)} coast shapes and {len(buildings)} buildings. Send me this.")

print("Finding the busiest routes...", flush=True)
day = json.loads((ROOT / "city.json").read_text(encoding="utf-8"))["day"]
con = duckdb.connect()
rows = con.execute(f"""
    SELECT hour(started_at) AS h, start_station_id, end_station_id, count(*) AS n
    FROM read_parquet('{(ROOT / 'clean' / '*.parquet').as_posix()}')
    WHERE started_at::date = DATE '{day}' AND end_station_id IS NOT NULL
      AND start_station_id <> end_station_id
    GROUP BY 1, 2, 3
    QUALIFY row_number() OVER (PARTITION BY h ORDER BY n DESC,
                               start_station_id, end_station_id) <= 250
    ORDER BY h, n DESC""").fetchall()


def key(s):                      # same station key rule as the warehouse
    s = s.strip()
    head, dot, tail = s.partition(".")
    return s + "0" if dot and head.isdigit() and tail.isdigit() and len(tail) == 1 else s


flows = [[] for _ in range(24)]
for h, a, b, n in rows:
    flows[h].append([key(a), key(b), n])

path = ROOT / "geo.json"
path.write_text(json.dumps({"day": day, "coast": coast, "buildings": buildings,
                            "flows": flows}, separators=(",", ":")), encoding="utf-8")
print(f"\nCoast shapes: {len(coast)}  Buildings: {len(buildings):,}  Routes: {len(rows):,}")
print(f"Saved {path}  ({path.stat().st_size / 1024:,.0f} KB)")
