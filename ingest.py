"""Download 24 months of NYC Citi Bike trips and save them as Parquet.

Safe to stop and run again: finished months are skipped.
"""
import csv, os, re, shutil, sys, urllib.request, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import duckdb

BASE = os.environ.get("TRIP_BASE", "https://s3.amazonaws.com/tripdata")
START, END = "202412", "202611"          # first and last month, inclusive

ROOT = Path(__file__).resolve().parent / "trip_data"
ZIPS, TMP, OUT, LOG = ROOT / "zips", ROOT / "tmp", ROOT / "parquet", ROOT / "ingest_log.csv"


def wanted_months():
    y, m = int(START[:4]), int(START[4:])
    while f"{y}{m:02d}" <= END:
        yield f"{y}{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def list_files():
    """Map month -> file name, read from the official file listing."""
    url = os.environ.get("TRIP_LIST", BASE)
    with urllib.request.urlopen(url, timeout=60) as r:
        tree = ET.fromstring(r.read())
    if any(e.tag.endswith("IsTruncated") and e.text == "true" for e in tree.iter()):
        sys.exit("File list is incomplete. Send me this message.")
    found = {}
    for e in tree.iter():
        if e.tag.endswith("Key"):
            hit = re.fullmatch(r"(\d{6})-citibike-tripdata(\.csv)?\.zip", e.text)
            if hit:                      # skips Jersey City (JC-) files
                found[hit.group(1)] = e.text
    return found


def download(name):
    target = ZIPS / name
    if target.exists():
        return target
    part = ZIPS / (name + ".part")
    with urllib.request.urlopen(f"{BASE}/{name}", timeout=120) as r, open(part, "wb") as f:
        expected = r.headers.get("Content-Length")
        shutil.copyfileobj(r, f, 1024 * 1024)
    if expected and part.stat().st_size != int(expected):
        sys.exit(f"{name}: download was cut off. Run the script again.")
    part.rename(target)
    return target


def extract_csvs(zip_path, folder):
    """Extract every CSV, including ones inside a zip within the zip."""
    with zipfile.ZipFile(zip_path) as z:
        for i, info in enumerate(z.infolist()):
            base = Path(info.filename).name
            if "__MACOSX" in info.filename or base.startswith("."):
                continue
            if base.lower().endswith((".csv", ".zip")):
                dest = folder / f"{zip_path.stem}_{i}_{base}"
                with z.open(info) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
                if base.lower().endswith(".zip"):
                    extract_csvs(dest, folder)
                    dest.unlink()
    return sorted(folder.glob("*.csv"))


def data_lines(path):
    """Rows in a CSV, counted without DuckDB, as an independent check."""
    with open(path, "rb") as f:
        return sum(1 for line in f if line.strip()) - 1


def convert(month, zip_path):
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True)
    files = extract_csvs(zip_path, TMP)
    if not files:
        sys.exit(f"{month}: no CSV found in {zip_path.name}")
    expected = sum(data_lines(p) for p in files)
    part = OUT / f"{month}.parquet.part"
    src = "[" + ",".join("'" + p.as_posix().replace("'", "''") + "'" for p in files) + "]"
    dst = part.as_posix().replace("'", "''")
    con = duckdb.connect()
    # Everything is read as text so station IDs like 6140.10 stay intact.
    con.execute(f"""COPY (SELECT * FROM read_csv({src}, header=true,
                    all_varchar=true, union_by_name=true))
                    TO '{dst}' (FORMAT parquet, COMPRESSION zstd)""")
    rows = con.execute(f"SELECT count(*) FROM read_parquet('{dst}')").fetchone()[0]
    con.close()
    if rows != expected:
        sys.exit(f"{month}: CSV has {expected} rows but Parquet has {rows}. Send me this.")
    part.replace(OUT / f"{month}.parquet")
    shutil.rmtree(TMP)
    return len(files), rows


def main():
    for d in (ZIPS, OUT):
        d.mkdir(parents=True, exist_ok=True)
    (ROOT / ".gitignore").write_text("*\n")      # raw data never goes to GitHub
    available = list_files()
    missing = [m for m in wanted_months() if m not in available]
    if missing:
        sys.exit(f"Not in the official list: {', '.join(missing)}. Send me this.")
    for month in wanted_months():
        if (OUT / f"{month}.parquet").exists():
            print(month, "already done")
            continue
        print(month, "downloading...", flush=True)
        zip_path = download(available[month])
        print(month, "converting...", flush=True)
        files, rows = convert(month, zip_path)
        new = not LOG.exists()
        with open(LOG, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["month", "source_file", "csv_files", "rows"])
            w.writerow([month, zip_path.name, files, rows])
        zip_path.unlink()                        # frees disk space
        print(f"{month} done: {rows:,} rows")
    con = duckdb.connect()
    total = con.execute(
        f"SELECT count(*) FROM read_parquet('{OUT.as_posix()}/*.parquet', union_by_name=true)"
    ).fetchone()[0]
    print(f"\nALL DONE. {total:,} trips saved.")


if __name__ == "__main__":
    main()
