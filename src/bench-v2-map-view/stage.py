"""
Stage observation counts for ContrailBench v2 map view.

## Data

ContrailBench v2 evaluation datasets, one file per hour and flight level:
gs://contrails-301217-contrail-bench/v2/evaluation-datasets/

An observation is one 0.25 degree grid cell, in one hour, at one flight level.
`flagged_cells` are what the hit rates are scored on: cells in PCR (IAGOS, GRUAN) or with a
contrail seen by satellite (ContrailWatch, Imperial):
https://github.com/contrailcirrus/contrail-bench/blob/26a47ae/contrailbench/data.py
`sampled_cells` are all cells observed. Only IAGOS and GRUAN record these.

## Output

data/coverage.csv: observations per day, region and source. For PCR rates, also the flight
distance (IAGOS) or number of samples (GRUAN), in PCR and in total.
data/locations/<source>.parquet: observations per season in each 0.25 degree cell, for the map.
Counts all observations where recorded (IAGOS, GRUAN), otherwise contrail observations.

## Setup & Run

From this directory, download input files:

```bash
$ mkdir -p staging
$ gsutil -m cp -r gs://contrails-301217-contrail-bench/v2/evaluation-datasets/{iagos,gruan,contrailwatch,imperial-attributions} staging/
```

Count observations:

```bash
$ uv run stage.py
```
"""

import datetime
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

STAGING = Path("staging")
REGIONS = Path("data/regions.json")
COVERAGE = Path("data/coverage.csv")
LOCATIONS = Path("data/locations")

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
    return row * LONGITUDES + col


def count_day(
    folder: str, date: datetime.date, paths: list[Path]
) -> tuple[list[dict], dict[tuple[str, str], np.ndarray]]:
    """Count one day of observations from one dataset."""
    frames = [pd.read_parquet(path) for path in paths]
    df = pd.concat([f for f in frames if len(f)] or frames[:1], ignore_index=True)

    season = next(name for name, months in SEASONS.items() if date.month in months)
    locations = {
        (source, season): locate(df, sampled or flagged)
        for source, (source_folder, flagged, sampled) in SOURCES.items()
        if source_folder == folder
    }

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
        timestamp = int(path.stem.split("_")[0])
        date = datetime.datetime.fromtimestamp(timestamp, datetime.UTC).date()
        files[path.parent.name, date].append(path)

    dates = sorted({date for _, date in files})
    if not dates:
        raise SystemExit(f"No input files in {STAGING}/")

    # a partial download would silently undercount
    jobs = [(folder, date, files[folder, date]) for folder in FOLDERS for date in dates]
    for folder, date, paths in jobs:
        if len(paths) != FILES_PER_DAY:
            raise SystemExit(f"{folder} {date}: found {len(paths)} of {FILES_PER_DAY} files")

    rows = []
    grids = defaultdict(lambda: np.zeros(LATITUDES * LONGITUDES, dtype=np.int32))
    with ProcessPoolExecutor() as pool:
        for day_rows, locations in pool.map(count_day, *zip(*jobs)):
            rows += day_rows
            for key, cells in locations.items():
                grids[key] += np.bincount(cells, minlength=LATITUDES * LONGITUDES).astype(np.int32)

    df = pd.DataFrame(rows).sort_values(["date", "region", "source"])
    df["sampled_cells"] = df["sampled_cells"].astype("Int64")
    df.to_csv(COVERAGE, index=False)
    print(f"Wrote {len(df)} rows for {len(dates)} day(s) to {COVERAGE}")

    write_locations(grids)


def write_locations(grids: dict[tuple[str, str], np.ndarray]) -> None:
    """Write the non-empty grid cells, one file per source."""
    LOCATIONS.mkdir(exist_ok=True)
    for source in SOURCES:
        frames = []
        for (name, season), grid in sorted(grids.items()):
            if name != source:
                continue
            (cells,) = np.nonzero(grid)
            row, col = np.divmod(cells, LONGITUDES)
            frames.append(pd.DataFrame({
                "season": season,
                "longitude": (col / 4 - 180).astype("float32"),
                "latitude": (row / 4 - 90).astype("float32"),
                "observations": grid[cells],
            }))
        df = pd.concat(frames)
        df.to_parquet(LOCATIONS / f"{source}.parquet", index=False)
        print(f"Wrote {len(df)} rows to {LOCATIONS}/{source}.parquet")


if __name__ == "__main__":
    main()
