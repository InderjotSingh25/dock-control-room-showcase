**Live 3D map:** 
https://inderjotsingh25.github.io/dock-control-room-showcase/

# Dock Control Room

Where and when does New York run short of Citi Bikes? An end-to-end analytics project with a custom 3D Power BI visual.

![3D control room](images/control-room.png)

## Results

- 92,043,889 raw trips (Dec 2024 to Nov 2026): 91,975,671 clean and 68,218 rejected, each with a reason
- Next-hour net-flow forecast (LightGBM), tested on November 2026: average error 1.112 bikes per station-hour, against 1.301 for a four-week average (14.5% better)
- 3D map of 2,370 stations for 4 November 2026, with Midtown buildings, coastline, search and a guided tour

![Demand Pulse](images/demand-pulse.png)
![Station Balance](images/station-balance.png)

## Pipeline

Trip files and live station feed -> Python -> Parquet -> DuckDB and dbt (with tests) -> LightGBM -> Power BI and a Three.js custom visual

| File | Purpose |
| --- | --- |
| `collect.py` | Snapshot of live station status |
| `ingest.py`, `clean.py` | Download, convert, validate and clean trips |
| `get_weather.py`, `warehouse/` | Weather and the dbt warehouse |
| `analysis.py` | Station types and forecast |
| `prepare_3d.py`, `get_geo.py` | Data for the 3D map |
| `export_powerbi.py` | Summary tables for Power BI |
| `visual/` | Source of the 3D Power BI visual |

To build the visual, copy the generated `city.json` and `geo.json` into `visual/src`, then run `npm install three@0.128.0` and `pbiviz package` inside `visual`.

## Limits

- The 3D map's data is built into the visual, so report slicers do not filter it.
- Map bikes are a sample of the busiest routes, drawn in straight lines.
- The forecast was tested on one month and can miss sharp spikes.
- Negative net flow does not prove a station was empty, because trucks also move bikes.
- Lost-ride estimates and a truck plan are not built yet. They need several weeks of station snapshots.

Data: Citi Bike system data, NYC Open Data and Open-Meteo. Raw data is not included.
