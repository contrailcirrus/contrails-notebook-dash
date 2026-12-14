"""
Stage observation counts for ContrailBench v2 map view.

## Data

Evaluation datasets, one file per hour and flight level:
2025 (ContrailBench v2): gs://contrails-301217-contrail-bench/v2/evaluation-datasets/
2024 (ContrailBench v1): gs://contrailbench-public-data/v1/
There are no Imperial attributions for 2024, and v1 ContrailWatch stops at 80 degrees latitude.

An observation is one 0.25 degree grid cell, in one hour, at one flight level.
`flagged_cells` are what the hit rates are scored on: cells in PCR (IAGOS, GRUAN) or with a
contrail seen by satellite (ContrailWatch, Imperial):
https://github.com/contrailcirrus/contrail-bench/blob/26a47ae/contrailbench/data.py
`sampled_cells` are all cells observed. Only IAGOS and GRUAN record these.

## Output

data/<year>/coverage.csv: observations per day, region and source. For PCR rates, also the
flight distance (IAGOS) or number of samples (GRUAN), in PCR and in total.
data/<year>/locations/<source>.parquet: observations per season in each 0.25 degree cell, for
the map. `total` counts all observations where recorded (IAGOS, GRUAN), otherwise contrail
observations. `pcr` counts those in PCR (IAGOS, GRUAN only).

## Setup & Run

From this directory, download input files (about 1.1 million):

```bash
$ V2=gs://contrails-301217-contrail-bench/v2/evaluation-datasets
$ V1=gs://contrailbench-public-data/v1
$ for source in iagos gruan contrailwatch imperial-attributions; do
    mkdir -p ../../staging/$source
    gcloud storage cp --no-clobber "$V2/$source/*_???.pq" ../../staging/$source/
  done
$ for source in iagos gruan contrailwatch; do
    gcloud storage cp --no-clobber "$V1/$source/*_???.pq" ../../staging/$source/
  done
```

Count observations:

```bash
$ uv run stage.py
```
"""

import datetime
import json
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

# outside src/, which the site builder crawls
STAGING = Path("../../staging")
DATA = Path("data")
REGIONS = DATA / "regions.json"

# the 0.25 degree grid of the input data
LATITUDES = 721
LONGITUDES = 1440

# same months as the benchmark's postprocess.py
SEASONS = {
    "winter": (12, 1, 2),
    "spring": (3, 4, 5),
    "summer": (6, 7, 8),
    "autumn": (9, 10, 11),
}

# v1 folders hold other files too
FILENAME = re.compile(r"\d{10}_\d{3}\.pq")

# 24 hours x 18 flight levels
FILES_PER_DAY = 24 * 18

# source: (folder, flagged column, sampled column)
SOURCES = {
    "iagos": ("iagos", "pcr_distance", "total_distance"),
    "gruan": ("gruan", "pcr_count", "total_count"),
    "contrailwatch": ("contrailwatch", "attributed_flight_distance", None),
    "imperial_low": ("imperial-attributions", "attributed_flight_distance_low", None),
    "imperial_medium": ("imperial-attributions", "attributed_flight_distance_medium", None),
    "imperial_high": ("imperial-attributions", "attributed_flight_distance_high", None),
}
FOLDERS = sorted({folder for folder, _, _ in SOURCES.values()})
UNAVAILABLE = {(2024, "imperial-attributions")}


def region_masks(df: pd.DataFrame):
    """Yield each region with a mask of the rows inside it."""
    yield "global", pd.Series(True, index=df.index)
    for region in json.loads(REGIONS.read_text())["regions"]:
        west, east, south, north = region["bounds"]
        inside = df["longitude"].between(west, east) & df["latitude"].between(south, north)
        yield region["key"], inside


def locate(df: pd.DataFrame, column: str) -> np.ndarray:
    """Get the grid cell index of each observation."""
    seen = df.loc[df[column] > 0, ["latitude", "longitude"]].to_numpy(dtype=float)
    row, col = np.rint((seen + [90, 180]) * 4).astype(int).T
    return row * LONGITUDES + col % LONGITUDES


def count_day(
    folder: str, date: datetime.date, paths: list[Path]
) -> tuple[list[dict], dict[tuple[str, str, str], np.ndarray]]:
    """Count one day of observations from one dataset."""
    frames = [pd.read_parquet(path) for path in paths]
    df = pd.concat([f for f in frames if len(f)] or frames[:1], ignore_index=True)

    season = next(name for name, months in SEASONS.items() if date.month in months)
    locations = {}
    for source, (source_folder, flagged, sampled) in SOURCES.items():
        if source_folder != folder:
            continue
        locations[source, season, "total"] = locate(df, sampled or flagged)
        if sampled:
            locations[source, season, "pcr"] = locate(df, flagged)

    rows = []
    for region, inside in region_masks(df):
        for source, (source_folder, flagged, sampled) in SOURCES.items():
            if source_folder != folder:
                continue
            rows.append({
                "date": date,
                "region": region,
                "source": source,
                "flagged_cells": (inside & (df[flagged] > 0)).sum(),
                "sampled_cells": (inside & (df[sampled] > 0)).sum() if sampled else None,
                "pcr_amount": round(float(df.loc[inside, flagged].sum()), 1) if sampled else None,
                "sampled_amount": round(float(df.loc[inside, sampled].sum()), 1) if sampled else None,
            })
    return rows, locations


def main() -> None:
    """Program entrypoint."""
    files = defaultdict(list)
    for path in STAGING.glob("*/*.pq"):
        if not FILENAME.fullmatch(path.name):
            continue
        timestamp = int(path.stem.split("_")[0])
        date = datetime.datetime.fromtimestamp(timestamp, datetime.UTC).date()
        files[path.parent.name, date].append(path)

    dates = sorted({date for _, date in files})
    if not dates:
        raise SystemExit(f"No input files in {STAGING}/")

    # a partial download would silently undercount
    jobs = [
        (folder, date, files[folder, date])
        for folder in FOLDERS
        for date in dates
        if (date.year, folder) not in UNAVAILABLE
    ]
    for folder, date, paths in jobs:
        if len(paths) != FILES_PER_DAY:
            raise SystemExit(f"{folder} {date}: found {len(paths)} of {FILES_PER_DAY} files")

    rows = []
    grids = defaultdict(lambda: np.zeros(LATITUDES * LONGITUDES, dtype=np.int32))
    with ProcessPoolExecutor() as pool:
        for (_, date, _), (day_rows, locations) in zip(jobs, pool.map(count_day, *zip(*jobs))):
            rows += day_rows
            for key, cells in locations.items():
                grid = grids[date.year, *key]
                grid += np.bincount(cells, minlength=LATITUDES * LONGITUDES).astype(np.int32)

    df = pd.DataFrame(rows).sort_values(["date", "region", "source"])
    df["sampled_cells"] = df["sampled_cells"].astype("Int64")
    for year, coverage in df.groupby(df["date"].map(lambda date: date.year)):
        (DATA / str(year)).mkdir(exist_ok=True)
        path = DATA / str(year) / "coverage.csv"
        coverage.to_csv(path, index=False)
        print(f"Wrote {len(coverage)} rows for {coverage['date'].nunique()} day(s) to {path}")
        write_locations(year, grids)


def write_locations(year: int, grids: dict[tuple[int, str, str, str], np.ndarray]) -> None:
    """Write the non-empty grid cells of one year, one file per source."""
    folder = DATA / str(year) / "locations"
    folder.mkdir(exist_ok=True)
    for source, (_, _, sampled) in SOURCES.items():
        frames = []
        for season in sorted(SEASONS):
            if (year, source, season, "total") not in grids:
                continue
            total = grids[year, source, season, "total"]
            (cells,) = np.nonzero(total)
            row, col = np.divmod(cells, LONGITUDES)
            frame = pd.DataFrame({
                "season": season,
                "longitude": (col / 4 - 180).astype("float32"),
                "latitude": (row / 4 - 90).astype("float32"),
                "total": total[cells],
            })
            if sampled:
                frame["pcr"] = grids[year, source, season, "pcr"][cells]
            frames.append(frame)
        if not frames:
            continue
        df = pd.concat(frames)
        df.to_parquet(folder / f"{source}.parquet", index=False)
        print(f"Wrote {len(df)} rows to {folder}/{source}.parquet")


if __name__ == "__main__":
    main()
