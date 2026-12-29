"""Download hourly New York weather from Open-Meteo into trip_data/weather.csv."""
import csv, datetime, json, os, urllib.request
from pathlib import Path

END = datetime.date.today() - datetime.timedelta(days=7)   # archive lags a few days
URL = os.environ.get("WEATHER_URL") or (
    "https://archive-api.open-meteo.com/v1/archive?latitude=40.75&longitude=-73.98"
    f"&start_date=2024-11-25&end_date={END}"
    "&hourly=temperature_2m,precipitation,snowfall,wind_speed_10m"
    "&timezone=America%2FNew_York")

with urllib.request.urlopen(URL, timeout=120) as r:
    h = json.load(r)["hourly"]
out = Path(__file__).resolve().parent / "trip_data" / "weather.csv"
cols = ["time", "temperature_2m", "precipitation", "snowfall", "wind_speed_10m"]
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    w.writerows(zip(*(h[c] for c in cols)))
print(f"Saved {len(h['time']):,} hours of weather, up to {h['time'][-1]}")
