"""
Stage data for the Oceanic Tracks dashboards.

Builds, from the track messages in `data/raw/`:

- `data/tracks.json`    map data for index.md: NAT-OTS on 27 Nov, PACOTS on 29 Nov
- `data/november.json`  map data for november.md: every day of November 2026 (1-30)
- `data/downloads/`     the same tracks as CSV (one row per waypoint) and JSON
                        (one object per track), with route codes, flight levels,
                        coordinates and sources, offered as downloads on the pages

A day D holds the tracks whose validity starts on D (UTC). Only the PACOTS
westbound tracks that start at 1900Z run past midnight, until 0800Z on D+1.

## Inputs (all in `data/`)

- `raw/faa-nat-tracks-2026-11.txt`: Shanwick (EGGX) and Gander (CZQX) NAT track
  messages, from FAA's feed at nms.aim.faa.gov via Internet Archive snapshots.
- `raw/faa-kzak-pacots-2026-11.txt`: Oakland (KZAK) PACOTS track NOTAMs from the
  FAA NOTAM Search archive. These are westbound only.
- `raw/flycharts-2026-11-29.json`: tracks scraped from flycharts.app. Used only
  for PACOTS eastbound on 29 Nov (issued by Fukuoka, not available from FAA), and
  marked `verified: false`.
- `fixes.json`: named fixes resolved from FAA CIFP cycle 2612 and the UK and
  Ireland AIP ENR 4.4, and France AIP ENR 4.4 for the Brest boundary points (all AIRAC 26 Nov 2026).
  Japanese fixes and JOWEN have no public official source; their positions are from
  OpenNav (unofficial) and are flagged as such on the map and in the downloads.

## Run

From this directory (standard library only):

```bash
$ python3 stage.py
```
"""

import csv
import json
import re
from datetime import date
from pathlib import Path

DATA = Path(__file__).parent / "data"
RAW = DATA / "raw"

NAT_COORD = re.compile(r"^(\d{2})(30)?/(\d{2})$")  # 65/30 = 65N 30W, 6230/10 = 62.5N 10W
PAC_COORD = re.compile(r"^(\d{2})N(\d{2,3})([EW])$")  # 42N160E
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


# ----- Reading the track messages -----


def parse_nat_messages(text, year=2026):
    """Return NAT tracks from FAA NAT track message text.

    Each message part starts with "EGGX1127/26 (issued ...)", then a validity
    line like "NOV 27/1130Z TO NOV 27/1900Z", then tracks:
        A BALIX 60/20 61/30 60/40 58/50 DORYY
        EAST LVLS NIL
        WEST LVLS 340 350 360 370 400
    """
    tracks = []
    notam = valid = None
    lines = [line.strip() for line in text.splitlines()]
    for i, line in enumerate(lines):
        if m := re.match(r"^([A-Z]{4})(\d{4}/\d{2}) \(issued", line):
            notam = f"{m[1]} {m[2]}"
        elif m := re.match(r"^([A-Z]{3}) (\d{2})/(\d{4})Z TO ([A-Z]{3}) (\d{2})/(\d{4})Z$", line):
            valid = (iso_time(year, MONTHS[m[1]], m[2], m[3]), iso_time(year, MONTHS[m[4]], m[5], m[6]))
        elif (m := re.match(r"^([A-Z]) ([A-Z0-9/ ]+)$", line)) and lines[i + 1].startswith("EAST LVLS"):
            east, west = lines[i + 1].split("LVLS ")[1], lines[i + 2].split("LVLS ")[1]
            direction, levels = ("Eastbound", east) if east != "NIL" else ("Westbound", west)
            tracks.append(track("NAT-OTS", direction, m[1], m[2], valid, [f"FL{x}" for x in levels.split()], notam))
    return tracks


def parse_tdm(text):
    """Return PACOTS westbound tracks from lines like
    "A5695/26 | (TDM TRK J 261129050001 2611290500 2611292100 REDWD TRYSH 41N130W ... TUNTO"
    """
    tracks = []
    for line in text.splitlines():
        if m := re.match(r"^(\S+) \| \(TDM TRK (\w+) \d+ (\d{10}) (\d{10}) (.*)$", line):
            valid = (tdm_time(m[3]), tdm_time(m[4]))
            tracks.append(track("PACOTS", "Westbound", m[2], m[5], valid, None, f"KZAK {m[1]}"))
    return tracks


def track(system, direction, id, route, valid, flight_levels, official_source):
    return {
        "system": system,
        "direction": direction,
        "id": id,
        "route": route.strip(),
        "valid_from_utc": valid[0],
        "valid_to_utc": valid[1],
        "flight_levels": flight_levels,
        "official_source": official_source,
    }


def iso_time(year, month, day, hhmm):
    return f"{year}-{month:02d}-{int(day):02d}T{hhmm[:2]}:{hhmm[2:]}Z"


def tdm_time(s):
    """'2611291900' -> '2026-11-29T19:00Z'"""
    return iso_time(2000 + int(s[:2]), int(s[2:4]), s[4:6], s[6:])


# ----- Turning routes into map paths -----


def parse_token(tok):
    """Return [lon, lat] for a lat/lon route token, or None for a named fix."""
    if m := NAT_COORD.match(tok):
        return [-float(m[3]), float(m[1]) + (0.5 if m[2] else 0)]
    if m := PAC_COORD.match(tok):
        lon = float(m[2]) * (-1 if m[3] == "W" else 1)
        return [lon, float(m[1])]
    return None


# Fix names are only unique within a region, so a lookup can pick up a namesake
# elsewhere (e.g. MORAY near Tokyo vs MORAY in Kansas). Fixes must fall in these
# longitude ranges for their track system.
EXPECTED_LONGITUDES = {
    "NAT-OTS": lambda lon: -80 < lon < 0,
    "PACOTS": lambda lon: lon < -115 or lon > 115,
}


def route_waypoints(route, fixes, system):
    """Each route token with its coordinates and where they came from.
    Fixes without public coordinates get lat/lon None."""
    waypoints = []
    for tok in route.split():
        point, source = parse_token(tok), "track message"
        if point is None and tok in fixes:
            point, source = [fixes[tok]["lon"], fixes[tok]["lat"]], fixes[tok]["source"]
            if not EXPECTED_LONGITUDES[system](point[0]):
                raise ValueError(f"Fix {tok} at {point} is outside the {system} area; check fixes.json")
        if point is None:
            waypoints.append({"name": tok, "lat": None, "lon": None, "coordinate_source": "no public coordinates"})
        else:
            lon, lat = point
            waypoints.append({"name": tok, "lat": round(lat, 5), "lon": round(lon, 5), "coordinate_source": source})
    return waypoints


def route_to_path(waypoints):
    """Map path [[lon, lat], ...] from the waypoints we could place."""
    path = [[w["lon"], w["lat"]] for w in waypoints if w["lat"] is not None]
    return [[round(x, 5), round(y, 5)] for x, y in unwrap(path)]


def unwrap(path):
    """Unwrap longitudes so consecutive points never jump more than 180 deg,
    and shift Pacific tracks to sit around -180 so flat maps draw them together."""
    out = [list(path[0])]
    for lon, lat in path[1:]:
        prev = out[-1][0]
        while lon - prev > 180:
            lon -= 360
        while lon - prev < -180:
            lon += 360
        out.append([lon, lat])
    if sum(p[0] for p in out) / len(out) > 0:
        out = [[lon - 360, lat] for lon, lat in out]
    return out


def add_paths(tracks, fixes):
    for t in tracks:
        t["waypoints"] = route_waypoints(t["route"], fixes, t["system"])
        t["path"] = route_to_path(t["waypoints"])
        t["unresolved_fixes"] = [w["name"] for w in t["waypoints"] if w["lat"] is None]
        t["unofficial_fixes"] = [w["name"] for w in t["waypoints"] if w["coordinate_source"].startswith("OpenNav")]
        t["verified"] = t["official_source"] is not None
    return tracks


# ----- Grouping tracks by day -----


def start_day(t):
    """The UTC date a track's validity starts, e.g. '2026-11-29'."""
    return t["valid_from_utc"][:10]


def tracks_for(day, tracks, systems=("NAT-OTS", "PACOTS")):
    order = {"Westbound": 0, "Eastbound": 1}
    found = [t for t in tracks if start_day(t) == day and t["system"] in systems]
    return sorted(found, key=lambda t: (t["system"] != "NAT-OTS", order[t["direction"]], t["id"]))


def main():
    fixes = json.loads((DATA / "fixes.json").read_text())
    nat = parse_nat_messages((RAW / "faa-nat-tracks-2026-11.txt").read_text())
    pacots_west = parse_tdm((RAW / "faa-kzak-pacots-2026-11.txt").read_text())
    official = add_paths(nat + pacots_west, fixes)

    # PACOTS eastbound for 29 Nov from flycharts (unverified). Its westbound
    # tracks double as a check that flycharts matches the official NOTAMs.
    flycharts = json.loads((RAW / "flycharts-2026-11-29.json").read_text())["tracks"]
    by_id = {t["id"]: t for t in tracks_for("2026-11-29", official, ["PACOTS"])}
    for t in flycharts:
        if t["system"] == "PACOTS" and t["direction"] == "Westbound":
            o = by_id[t["id"]]
            if (t["route"], t["valid_from_utc"], t["valid_to_utc"]) != (o["route"], o["valid_from_utc"], o["valid_to_utc"]):
                raise ValueError(f"flycharts PACOTS westbound {t['id']} differs from the official NOTAM")
    pacots_east = add_paths(
        [
            track("PACOTS", "Eastbound", t["id"], t["route"], (t["valid_from_utc"], t["valid_to_utc"]), None, None)
            for t in flycharts
            if t["system"] == "PACOTS" and t["direction"] == "Eastbound"
        ],
        fixes,
    )

    # One-day map: NAT for 27 Nov, PACOTS (both directions) for 29 Nov
    one_day = tracks_for("2026-11-27", official, ["NAT-OTS"]) + pacots_east + tracks_for("2026-11-29", official, ["PACOTS"])
    write_downloads(
        "oceanic-tracks-nat-2026-11-27-pacots-2026-11-29",
        one_day,
        "Organized oceanic tracks: NAT-OTS for 27 November 2026 and PACOTS for 29 November 2026 (Contrails.org oceanic tracks map).",
    )

    # Month map: official tracks, plus PACOTS eastbound where we have it (29 Nov only)
    days = [date(2026, 11, d).isoformat() for d in range(1, 31)]
    all_tracks = official + pacots_east
    month = [t for d in days for t in tracks_for(d, all_tracks)]
    write_downloads(
        "oceanic-tracks-2026-11",
        month,
        "Organized oceanic tracks for November 2026: NAT-OTS (both directions) and PACOTS westbound from official track "
        "messages, plus PACOTS eastbound for 29 November from an unofficial relay.",
    )

    write("tracks.json", {"tracks": for_map(one_day)})
    november = {"days": [{"date": d, "tracks": for_map(tracks_for(d, all_tracks))} for d in days]}
    write("november.json", november)

    print(f"tracks.json: {len(one_day)} tracks")
    for d in november["days"]:
        nat_n = sum(t["system"] == "NAT-OTS" for t in d["tracks"])
        pac_n = len(d["tracks"]) - nat_n
        print(f"{d['date']}: NAT {nat_n:2}  PACOTS {pac_n}")
    unresolved = sorted({f for t in official + pacots_east for f in t["unresolved_fixes"]})
    print("Fixes without public coordinates:", ", ".join(unresolved))


def write(name, obj):
    (DATA / name).write_text(json.dumps(obj, separators=(",", ":")))


def for_map(tracks):
    """Tracks without the per-waypoint detail (that's in the downloads), to keep map data small."""
    return [{k: v for k, v in t.items() if k != "waypoints"} for t in tracks]


# ----- Downloads -----

DOWNLOAD_NOTES = [
    "One record per track. date is the UTC date the track's validity starts, as on the map. "
    "PACOTS westbound tracks starting at 1900Z run until 0800Z the next day.",
    "route is the route as written in the track message. Waypoints are its tokens in order: named fixes (e.g. BALIX) "
    "or coordinates (NAT '60/20' = 60N 20W, '6030/40' = 60.5N 40W; PACOTS '42N160E').",
    "lat/lon are decimal degrees (WGS 84), longitude -180 to 180. Named fixes are placed using FAA CIFP cycle 2612 and the "
    "UK, Ireland and France AIP ENR 4.4 (AIRAC 26 Nov 2026). Fixes in Japanese airspace and JOWEN (Canada) have no "
    "public official source: their positions are from OpenNav (opennav.com), an unofficial navigation-data site, and "
    "coordinate_source says so. Fixes with no position at all have empty lat/lon.",
    "flight_levels are in hundreds of feet (340 = FL340), as listed in the NAT track message. PACOTS track NOTAMs do not list them.",
    "source is the official message (NOTAM number). NAT messages are from FAA's NAT feed (nms.aim.faa.gov), recovered from "
    "Internet Archive snapshots; PACOTS westbound from the FAA NOTAM Search archive (Oakland, KZAK). "
    "Records with verified = false are from an unofficial relay (flycharts.app) and could not be checked.",
    "Not for navigation. Map and data: Contrails.org, CC BY 4.0.",
]


def download_record(t):
    return {
        "date": start_day(t),
        "system": t["system"],
        "direction": t["direction"],
        "track": t["id"],
        "valid_from_utc": t["valid_from_utc"],
        "valid_to_utc": t["valid_to_utc"],
        "flight_levels": [int(f[2:]) for f in t["flight_levels"]] if t["flight_levels"] else None,
        "route": t["route"],
        "waypoints": [{**w, "lon": normalise_lon(w["lon"])} for w in t["waypoints"]],
        "source": t["official_source"] or "flycharts.app relay (unofficial)",
        "verified": t["verified"],
    }


def normalise_lon(lon):
    return None if lon is None else round((lon + 180) % 360 - 180, 5)


def write_downloads(name, tracks, description):
    """Write DATA/downloads/<name>.json (one object per track) and .csv (one row per waypoint)."""
    folder = DATA / "downloads"
    folder.mkdir(exist_ok=True)
    records = [download_record(t) for t in tracks]

    doc = {"description": description, "notes": DOWNLOAD_NOTES, "tracks": records}
    (folder / f"{name}.json").write_text(json.dumps(doc, indent=1))

    columns = ["date", "system", "direction", "track", "valid_from_utc", "valid_to_utc", "flight_levels",
               "source", "verified", "waypoint_order", "waypoint", "lat", "lon", "coordinate_source"]
    with open(folder / f"{name}.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(columns)
        for r in records:
            levels = " ".join(map(str, r["flight_levels"])) if r["flight_levels"] else ""
            for i, w in enumerate(r["waypoints"], start=1):
                out.writerow([r["date"], r["system"], r["direction"], r["track"], r["valid_from_utc"],
                              r["valid_to_utc"], levels, r["source"], str(r["verified"]).lower(), i, w["name"], w["lat"], w["lon"],
                              w["coordinate_source"]])


if __name__ == "__main__":
    main()
