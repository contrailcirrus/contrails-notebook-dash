"""
Stage data for the Oceanic Tracks dashboard.

The map shows NAT-OTS tracks for 27 November 2026 (westbound day tracks and
the following night's eastbound tracks) and PACOTS tracks for 29 November 2026.

## Inputs (all in `data/`)

- `raw/faa-nat-tracks-2026-11-27.txt`: official NAT track messages EGGX 1127/26
  (westbound) and CZQX 1128/26 (eastbound), as served by FAA at
  https://nms.aim.faa.gov/datanat/nat.json, recovered from Internet Archive
  snapshots (URLs in the file header).
- `raw/faa-kzak-pacots-tdm-2026-11-29.txt`: official Oakland (KZAK) PACOTS TDM
  NOTAMs A5695/26 to A5700/26 (westbound tracks), from FAA NOTAM Search.
- `raw/flycharts-2026-11-29.json`: tracks scraped from flycharts.app, used only
  for PACOTS eastbound tracks (issued by Fukuoka, not available from FAA). These
  are marked `verified: false`.
- `fixes.json`: named fixes resolved to coordinates from FAA CIFP cycle 2612 and
  the UK and Ireland AIP ENR 4.4 (AIRAC 26 Nov 2026).

## Run

From this directory (standard library only):

```bash
$ python3 stage.py
```

Writes `data/tracks.json`.
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
RAW = DATA / "raw"

NAT_COORD = re.compile(r"^(\d{2})(30)?/(\d{2})$")  # 65/30, 6230/10
PAC_COORD = re.compile(r"^(\d{2})N(\d{2,3})([EW])$")  # 42N160E
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def parse_token(tok):
    """Return [lon, lat] for a lat/lon route token, or None for a named fix."""
    m = NAT_COORD.match(tok)
    if m:
        lat = int(m[1]) + (0.5 if m[2] else 0)
        return [-float(m[3]), lat]
    m = PAC_COORD.match(tok)
    if m:
        lon = float(m[2]) * (-1 if m[3] == "W" else 1)
        if lon == 180:
            lon = 180.0 if m[3] == "E" else -180.0
        return [lon, float(m[1])]
    return None


def nat_time(year, mon, dd, hhmm):
    return f"{year}-{MONTHS[mon]:02d}-{int(dd):02d}T{hhmm[:2]}:{hhmm[2:]}Z"


def parse_nat_messages(text, year=2026):
    """Return NAT tracks from FAA NAT track message text."""
    tracks = []
    notam, valid = None, None
    lines = [l.strip() for l in text.splitlines()]
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Z]{4}\d{4}/\d{2}) \(issued", line)
        if m:
            notam = m[1]
            continue
        m = re.match(r"^([A-Z]{3}) (\d{2})/(\d{4})Z TO ([A-Z]{3}) (\d{2})/(\d{4})Z$", line)
        if m:
            valid = (nat_time(year, m[1], m[2], m[3]), nat_time(year, m[4], m[5], m[6]))
            continue
        m = re.match(r"^([A-Z]) ([A-Z0-9/ ]+)$", line)
        if not m or i + 2 >= len(lines):
            continue
        east = re.match(r"EAST LVLS (.*)", lines[i + 1])
        west = re.match(r"WEST LVLS (.*)", lines[i + 2])
        if not (east and west):
            continue
        direction, levels = ("Eastbound", east[1]) if east[1] != "NIL" else ("Westbound", west[1])
        tracks.append(
            {
                "system": "NAT-OTS",
                "direction": direction,
                "id": m[1],
                "route": m[2].strip(),
                "valid_from_utc": valid[0],
                "valid_to_utc": valid[1],
                "flight_levels": [f"FL{x}" for x in levels.split()],
                "official_source": f"{notam[:4]} {notam[4:]}",
            }
        )
    return tracks


def tdm_time(s):
    """'2611291900' -> '2026-11-29T19:00Z'"""
    return f"20{s[0:2]}-{s[2:4]}-{s[4:6]}T{s[6:8]}:{s[8:10]}Z"


def parse_tdm(text):
    """Return PACOTS westbound tracks from KZAK TDM NOTAMs."""
    tracks = []
    for line in text.splitlines():
        m = re.search(r"^(\S+) .*\(TDM TRK (\w+) \d+ (\d{10}) (\d{10}) (.*?) RTS/", line)
        if m:
            tracks.append(
                {
                    "system": "PACOTS",
                    "direction": "Westbound",
                    "id": m[2],
                    "route": m[5],
                    "valid_from_utc": tdm_time(m[3]),
                    "valid_to_utc": tdm_time(m[4]),
                    "flight_levels": None,
                    "official_source": f"KZAK {m[1]}",
                }
            )
    return tracks


def unwrap(path):
    """Unwrap longitudes so consecutive points never jump more than 180 deg."""
    out = [list(path[0])]
    for lon, lat in path[1:]:
        prev = out[-1][0]
        while lon - prev > 180:
            lon -= 360
        while lon - prev < -180:
            lon += 360
        out.append([lon, lat])
    # Keep every path in one longitude range (Pacific tracks around -180) so
    # flat maps draw them next to each other rather than a world apart.
    if sum(p[0] for p in out) / len(out) > 0:
        out = [[lon - 360, lat] for lon, lat in out]
    return out


def route_to_path(route, fixes):
    """Turn a route string into [[lon, lat], ...], skipping fixes we can't place."""
    path, unresolved = [], []
    for tok in route.split():
        point = parse_token(tok)
        if point is None and tok in fixes:
            point = [fixes[tok]["lon"], fixes[tok]["lat"]]
        if point is None:
            unresolved.append(tok)
        else:
            path.append(point)
    return [[round(x, 5), round(y, 5)] for x, y in unwrap(path)], unresolved


def main():
    fixes = json.loads((DATA / "fixes.json").read_text())
    nat = parse_nat_messages((RAW / "faa-nat-tracks-2026-11-27.txt").read_text())
    nat.sort(key=lambda t: t["direction"] != "Westbound")  # westbound first, as in the legend
    pac_west = parse_tdm((RAW / "faa-kzak-pacots-tdm-2026-11-29.txt").read_text())
    flycharts = json.loads((RAW / "flycharts-2026-11-29.json").read_text())

    # Cross-check flycharts' PACOTS westbound against the official TDMs
    official = {t["id"]: t for t in pac_west}
    for t in flycharts["tracks"]:
        if t["system"] == "PACOTS" and t["direction"] == "Westbound":
            o = official[t["id"]]
            if (t["route"], t["valid_from_utc"], t["valid_to_utc"]) != (o["route"], o["valid_from_utc"], o["valid_to_utc"]):
                raise ValueError(f"PACOTS westbound {t['id']} differs from the official TDM")

    pac_east = [
        {**{k: t[k] for k in ("system", "direction", "id", "route", "valid_from_utc", "valid_to_utc", "flight_levels")},
         "official_source": None}
        for t in flycharts["tracks"]
        if t["system"] == "PACOTS" and t["direction"] == "Eastbound"
    ]

    tracks = []
    for t in nat + pac_east + pac_west:
        path, unresolved = route_to_path(t["route"], fixes)
        tracks.append({**t, "verified": t["official_source"] is not None, "unresolved_fixes": unresolved, "path": path})

    out = {
        "description": "Organized oceanic tracks: NAT-OTS for 27 November 2026, PACOTS for 29 November 2026.",
        "sources": {
            "routes": "FAA track messages: NAT EGGX 1127/26 and CZQX 1128/26 (via nms.aim.faa.gov, Internet Archive copy); PACOTS westbound KZAK TDM NOTAMs; PACOTS eastbound via flycharts.app relay (unverified).",
            "fixes": "FAA CIFP cycle 2612; UK AIP and Ireland AIP ENR 4.4 (AIRAC 26 Nov 2026).",
        },
        "tracks": tracks,
    }
    (DATA / "tracks.json").write_text(json.dumps(out, indent=1))

    for t in tracks:
        flag = "ok " if t["verified"] else "UNV"
        print(
            f"{flag} {t['system']:8} {t['direction']:9} {t['id']:>2}  {t['valid_from_utc']}-{t['valid_to_utc'][-6:]}"
            f"  pts={len(t['path']):2}  unresolved={t['unresolved_fixes']}"
        )


if __name__ == "__main__":
    main()
