import csv, gzip, json, pathlib, time, urllib.request

BASE = "https://gbfs.citibikenyc.com/gbfs/en/"

def get(name):
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "dock-control-room"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

status = get("station_status.json")
ts = status["last_updated"]
out = pathlib.Path("data") / time.strftime("%Y-%m-%d", time.gmtime(ts))
out.mkdir(parents=True, exist_ok=True)

cols = ["station_id", "num_bikes_available", "num_ebikes_available",
        "num_docks_available", "num_bikes_disabled", "num_docks_disabled",
        "is_installed", "is_renting", "is_returning", "last_reported"]
with gzip.open(out / f"{ts}.csv.gz", "wt", newline="") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(status["data"]["stations"])

info = out / "stations.json.gz"
if not info.exists():
    with gzip.open(info, "wt") as f:
        json.dump(get("station_information.json"), f)
