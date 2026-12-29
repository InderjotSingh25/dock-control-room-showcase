"""Clean the trip files, reject bad rows with a reason, and check nothing is lost."""
import gzip, json, sys
from pathlib import Path
import duckdb

REPO = Path(__file__).resolve().parent
ROOT = REPO / "trip_data"
RAW, CLEAN, BAD = ROOT / "parquet", ROOT / "clean", ROOT / "rejected"


def q(path):
    return "'" + Path(path).as_posix().replace("'", "''") + "'"


def main():
    files = sorted(RAW.glob("*.parquet"))
    if len(files) != 24:
        sys.exit(f"Expected 24 monthly files, found {len(files)}. Run ingest.py again.")
    for d in (CLEAN, BAD):
        d.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET temp_directory={q(ROOT / 'duck_tmp')}")
    con.execute("SET preserve_insertion_order=false")

    # 1. Find duplicate ride IDs, in 16 small passes to save memory.
    everything = f"read_parquet({q(RAW / '*.parquet')}, union_by_name=true, filename=true, file_row_number=true)"
    con.execute("CREATE TABLE dup_ids(ride_id VARCHAR)")
    for b in range(16):
        print(f"checking duplicates {b + 1}/16", flush=True)
        con.execute(f"""INSERT INTO dup_ids SELECT ride_id FROM {everything}
                        WHERE hash(ride_id) % 16 = {b} GROUP BY ride_id HAVING count(*) > 1""")
    # For each duplicated ID keep one copy: the first one found.
    con.execute(f"""CREATE TABLE keep AS
        SELECT ride_id, min({{'f': parse_filename(filename), 'n': file_row_number}}) AS first
        FROM {everything} WHERE ride_id IN (SELECT ride_id FROM dup_ids) GROUP BY ride_id""")

    # 2. Clean one month at a time.
    report = []
    for f in files:
        month = f.stem
        print(month, "cleaning...", flush=True)
        con.execute(f"""CREATE OR REPLACE TEMP TABLE m AS
          WITH t AS (
            SELECT r.* EXCLUDE (file_row_number, started_at, ended_at),
                   r.started_at AS started_text, r.ended_at AS ended_text,
                   TRY_CAST(r.started_at AS TIMESTAMP) AS started_at,
                   TRY_CAST(r.ended_at AS TIMESTAMP) AS ended_at,
                   k.ride_id IS NOT NULL AND (k.first.f <> {q(f.name)}
                        OR k.first.n <> r.file_row_number) AS is_copy
            FROM read_parquet({q(f)}, file_row_number=true) r
            LEFT JOIN keep k ON r.ride_id = k.ride_id)
          SELECT *, CASE
              WHEN ride_id IS NULL OR trim(ride_id) = '' THEN 'no ride id'
              WHEN is_copy THEN 'duplicate ride id'
              WHEN started_at IS NULL OR ended_at IS NULL THEN 'bad timestamp'
              WHEN ended_at <= started_at THEN 'ends before it starts'
              WHEN date_diff('second', started_at, ended_at) < 60 THEN 'under 1 minute'
              WHEN date_diff('second', started_at, ended_at) > 86400 THEN 'over 24 hours'
              WHEN start_station_id IS NULL OR trim(start_station_id) = '' THEN 'no start station'
            END AS reason
          FROM t""")
        con.execute(f"""COPY (SELECT ride_id, rideable_type, member_casual, started_at, ended_at,
              date_diff('second', started_at, ended_at) AS duration_s,
              start_station_id, start_station_name, end_station_id, end_station_name,
              TRY_CAST(start_lat AS DOUBLE) AS start_lat, TRY_CAST(start_lng AS DOUBLE) AS start_lng,
              TRY_CAST(end_lat AS DOUBLE) AS end_lat, TRY_CAST(end_lng AS DOUBLE) AS end_lng
            FROM m WHERE reason IS NULL)
            TO {q(CLEAN / f.name)} (FORMAT parquet, COMPRESSION zstd)""")
        con.execute(f"""COPY (SELECT * EXCLUDE (is_copy) FROM m WHERE reason IS NOT NULL)
            TO {q(BAD / f.name)} (FORMAT parquet, COMPRESSION zstd)""")
        raw = con.execute(f"SELECT count(*) FROM read_parquet({q(f)})").fetchone()[0]
        good = con.execute(f"SELECT count(*) FROM read_parquet({q(CLEAN / f.name)})").fetchone()[0]
        bad = con.execute(f"SELECT count(*) FROM read_parquet({q(BAD / f.name)})").fetchone()[0]
        if raw != good + bad:
            sys.exit(f"{month}: {raw} raw rows but {good} clean + {bad} rejected.")
        report.append((month, raw, good, bad))

    # 3. Report.
    con.execute("CREATE TABLE rep(month VARCHAR, raw BIGINT, clean BIGINT, rejected BIGINT)")
    con.executemany("INSERT INTO rep VALUES (?,?,?,?)", report)
    con.execute(f"COPY rep TO {q(ROOT / 'quality_report.csv')} (HEADER)")
    raw, good, bad = [sum(r[i] for r in report) for i in (1, 2, 3)]
    print(f"\nRaw {raw:,} = clean {good:,} + rejected {bad:,} ({bad / raw:.2%})")
    print("\nWhy rows were rejected:")
    for reason, n in con.execute(f"""SELECT reason, count(*) FROM read_parquet(
            {q(BAD / '*.parquet')}, union_by_name=true) GROUP BY 1 ORDER BY 2 DESC""").fetchall():
        print(f"  {reason:<24}{n:>12,}")

    clean = f"read_parquet({q(CLEAN / '*.parquet')})"
    no_end = con.execute(f"""SELECT count(*) FROM {clean}
        WHERE end_station_id IS NULL OR trim(end_station_id) = ''""").fetchone()[0]
    print(f"\nClean trips with no end station (kept): {no_end:,}")

    lists = sorted(REPO.glob("data/*/stations.json.gz"))
    if not lists:
        print("No station list found. Run 'git pull' and then this script again.")
        return
    with gzip.open(lists[-1], "rt", encoding="utf-8") as f:
        names = [s["short_name"] for s in json.load(f)["data"]["stations"] if s.get("short_name")]
    con.execute("CREATE TABLE st(short_name VARCHAR)")
    con.executemany("INSERT INTO st VALUES (?)", [(n,) for n in names])
    share = con.execute(f"""SELECT avg(CASE WHEN start_station_id IN (SELECT short_name FROM st)
        THEN 1.0 ELSE 0 END) FROM {clean}""").fetchone()[0]
    print(f"Trips whose start station is in today's station list: {share:.2%}")


if __name__ == "__main__":
    main()
