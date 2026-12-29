"""Station types and next-hour net-flow forecast. Run after the dbt build."""
from pathlib import Path
import duckdb
import lightgbm as lgb
from sklearn.cluster import KMeans

ROOT = Path(__file__).resolve().parent / "trip_data"
TEST_START, TEST_END = "2026-11-01", "2026-12-01"
TRAIN_START = "2026-04-01"
GRID_START = "2026-03-01"            # extra month so the 4-week lags exist


def station_types(con):
    # Uses only data before the test month, so the forecast test stays fair.
    p = con.execute(f"""
      WITH h AS (SELECT *, hour(hour_start) AS hr, isodow(hour_start) >= 6 AS wknd
                 FROM fact_station_hour
                 WHERE hour_start >= TIMESTAMP '2025-11-01'
                   AND hour_start < TIMESTAMP '{TEST_START}')
      SELECT station_key,
             sum(departures + arrivals) AS moves,
             sum(departures + arrivals) FILTER (WHERE wknd)
                 / sum(departures + arrivals) AS weekend_share,
             coalesce(sum(net_flow) FILTER (WHERE NOT wknd AND hr BETWEEN 6 AND 9), 0)
                 / sum(departures + arrivals) AS am,
             coalesce(sum(net_flow) FILTER (WHERE NOT wknd AND hr BETWEEN 10 AND 15), 0)
                 / sum(departures + arrivals) AS midday,
             coalesce(sum(net_flow) FILTER (WHERE NOT wknd AND hr BETWEEN 16 AND 19), 0)
                 / sum(departures + arrivals) AS pm
      FROM h GROUP BY 1 ORDER BY 1""").df()
    busy = p[p.moves >= 500].copy()
    x = busy[["am", "midday", "pm", "weekend_share"]]
    x = (x - x.mean()) / x.std()
    busy["c"] = KMeans(n_clusters=4, n_init=20, random_state=42).fit_predict(x)
    mid = busy.groupby("c")[["am", "weekend_share"]].mean()
    source, sink = mid.am.idxmin(), mid.am.idxmax()        # am = arrivals - departures
    rest = mid.drop([source, sink]).weekend_share.sort_values()
    names = {source: "Morning source", sink: "Morning sink",
             rest.index[0]: "Balanced", rest.index[-1]: "Leisure"}
    p = p.merge(busy[["station_key", "c"]], on="station_key", how="left")
    p["station_type"] = p.c.map(names).fillna("Low traffic")
    out = p[["station_key", "station_type", "moves", "weekend_share", "am", "midday", "pm"]]
    con.register("types_df", out)
    con.execute("CREATE OR REPLACE TABLE station_segment AS SELECT * FROM types_df")
    print("\nStation types (average share of activity):")
    print(out.groupby("station_type")[["am", "pm", "weekend_share"]].mean().round(3))
    print(out.station_type.value_counts().to_string())


def build_features(con):
    print("\nBuilding forecast features...", flush=True)
    lags = ", ".join(f"lag(net, {n}) OVER w AS lag{n}"
                     for n in (1, 2, 24, 168, 336, 504, 672))
    con.execute(f"""
      CREATE OR REPLACE TEMP TABLE feat AS
      WITH hours AS (SELECT unnest(generate_series(TIMESTAMP '{GRID_START}',
              TIMESTAMP '{TEST_END}' - INTERVAL 1 HOUR, INTERVAL 1 HOUR)) AS hour_start),
      st AS (SELECT DISTINCT station_key FROM fact_station_hour
             WHERE hour_start >= TIMESTAMP '{GRID_START}'
               AND hour_start < TIMESTAMP '{TEST_START}'),
      grid AS (SELECT station_key, hour_start, coalesce(f.net_flow, 0) AS net
               FROM st CROSS JOIN hours
               LEFT JOIN fact_station_hour f USING (station_key, hour_start)),
      lagged AS (SELECT *, {lags} FROM grid
                 WINDOW w AS (PARTITION BY station_key ORDER BY hour_start))
      SELECT l.*, (lag168 + lag336 + lag504 + lag672) / 4.0 AS avg4w,
             hour(l.hour_start) AS hr, isodow(l.hour_start) AS dow,
             d.lat, d.lng, d.capacity,
             w.temperature_c AS temp_prev, w.precipitation_mm AS rain_prev
      FROM lagged l
      JOIN dim_station d USING (station_key)
      LEFT JOIN fact_weather_hour w ON w.hour_start = l.hour_start - INTERVAL 1 HOUR
      WHERE l.hour_start >= TIMESTAMP '{TRAIN_START}'""")


FEATURES = ["lag1", "lag2", "lag24", "lag168", "lag336", "lag504", "lag672", "avg4w",
            "hr", "dow", "lat", "lng", "capacity", "temp_prev", "rain_prev"]


def forecast(con):
    train = con.execute(f"""SELECT * FROM (SELECT net, {', '.join(FEATURES)} FROM feat
        WHERE hour_start < TIMESTAMP '{TEST_START}')
        USING SAMPLE reservoir(2000000 ROWS) REPEATABLE (42)""").df()
    print(f"Training on {len(train):,} rows...", flush=True)
    model = lgb.train({"objective": "huber", "learning_rate": 0.05, "num_leaves": 63,
                       "min_data_in_leaf": 200, "seed": 42, "verbosity": -1},
                      lgb.Dataset(train[FEATURES].astype("float32"), train.net),
                      num_boost_round=400)
    test = con.execute(f"""SELECT station_key, hour_start, net, {', '.join(FEATURES)}
        FROM feat WHERE hour_start >= TIMESTAMP '{TEST_START}'""").df()
    test["predicted"] = model.predict(test[FEATURES].astype("float32"))
    res = test[["station_key", "hour_start", "net", "predicted", "lag168", "avg4w"]]
    con.register("res_df", res)
    con.execute("""CREATE OR REPLACE TABLE forecast_test AS
        SELECT station_key, hour_start, net AS actual, predicted,
               lag168 AS same_hour_last_week, avg4w AS four_week_average FROM res_df""")
    scores = [("LightGBM", (res.net - res.predicted).abs().mean()),
              ("Same hour last week", (res.net - res.lag168).abs().mean()),
              ("4-week average", (res.net - res.avg4w).abs().mean())]
    con.execute("CREATE OR REPLACE TABLE forecast_scores(method VARCHAR, mae DOUBLE)")
    con.executemany("INSERT INTO forecast_scores VALUES (?,?)",
                    [(m, float(v)) for m, v in scores])
    print(f"\nForecast test on {TEST_START[:7]} ({len(res):,} station-hours)")
    print("Average error in bikes per station-hour (lower is better):")
    for method, mae in scores:
        print(f"  {method:<22}{mae:.3f}")
    best_simple = min(scores[1][1], scores[2][1])
    gain = 1 - scores[0][1] / best_simple
    print(f"\nLightGBM vs best simple method: {gain:+.1%}",
          "-> PASS" if gain > 0 else "-> FAIL, use the simple method")


def main():
    con = duckdb.connect(str(ROOT / "warehouse.duckdb"))
    con.execute(f"SET temp_directory='{(ROOT / 'duck_tmp').as_posix()}'")
    station_types(con)
    build_features(con)
    forecast(con)
    con.close()


if __name__ == "__main__":
    main()
