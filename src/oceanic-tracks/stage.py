"""
Stage data for the Oceanic Tracks dashboard (NAT-OTS and PACOTS, 29 Nov 2026).

## Inputs (all in this folder)

- `data/raw/flycharts-2026-11-29.json`: tracks scraped from flycharts.app, which
  relays FAA track messages. Used for the track list and route strings only.
- `data/raw/faa-nat-tracks-2026-11-29.txt`: official NAT track messages
  (EGGX 1129/26 westbound, CZQX 1130/26 eastbound) from https://nms.aim.faa.gov/nat.
- `data/raw/faa-kzak-pacots-tdm-2026-11-29.txt`: official Oakland (KZAK) PACOTS
  TDM NOTAMs A5695/26 to A5700/26 (westbound tracks) from FAA NOTAM Search.
- `data/fixes.json`: named fixes resolved to coordinates from FAA CIFP
  cycle 2612 and the UK and Ireland AIP ENR 4.4 (AIRAC 26 Nov 2026).

Each track's route is checked against the official message where one exists.
PACOTS eastbound tracks (issued by Fukuoka) were not available from FAA and
are marked `verified: false`.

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
RAW = HERE / "data" / "raw"

NAT_COORD = re.compile(r"^(\d{2})(30)?/(\d{2})$")  # 65/30, 6230/10
PAC_COORD = re.compile(r"^(\d{2})N(\d{2,3})([EW])$")  # 42N160E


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


def parse_nat_messages(text):
    """Map (direction, id) -> {route, levels} from FAA NAT track text."""
    out = {}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Z]) ([A-Z0-9/ ]+)$", line.strip())
        if not m or i + 2 >= len(lines):
            continue
        east = re.match(r"EAST LVLS (.*)", lines[i + 1].strip())
        west = re.match(r"WEST LVLS (.*)", lines[i + 2].strip())
        if not (east and west):
            continue
        for direction, lv in (("Eastbound", east[1]), ("Westbound", west[1])):
            if lv.strip() != "NIL":
                out[(direction, m[1])] = {
                    "route": m[2].strip(),
                    "levels": [f"FL{x}" for x in lv.split()],
                }
    return out


def parse_tdm(text):
    """Map track id -> {route, from, to, notam} from KZAK TDM NOTAMs."""
    out = {}
    for line in text.splitlines():
        m = re.search(
            r"^(\S+) .*\(TDM TRK (\w+) \d+ (\d{10}) (\d{10}) (.*?) RTS/", line
        )
        if m:
            out[m[2]] = {"notam": m[1], "from": m[3], "to": m[4], "route": m[5]}
    return out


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


def main():
    raw = json.loads((RAW / "flycharts-2026-11-29.json").read_text())
    fixes = json.loads((HERE / "data" / "fixes.json").read_text())
    nat = parse_nat_messages((RAW / "faa-nat-tracks-2026-11-29.txt").read_text())
    tdm = parse_tdm((RAW / "faa-kzak-pacots-tdm-2026-11-29.txt").read_text())

    tracks = []
    for t in raw["tracks"]:
        key = (t["direction"], t["id"])
        official = None
        if t["system"] == "NAT-OTS" and key in nat:
            official = nat[key]
            source = "EGGX 1129/26" if t["direction"] == "Westbound" else "CZQX 1130/26"
        elif t["system"] == "PACOTS" and t["direction"] == "Westbound" and t["id"] in tdm:
            official = tdm[t["id"]]
            source = f"KZAK {official['notam']}"
        else:
            source = None

        if official and official["route"] != t["route"]:
            raise ValueError(f"Route mismatch for {key}: {t['route']!r} vs {official['route']!r}")
        if official and "from" in official:
            # "2026-11-29T19:00Z" -> "2611291900" to compare with the TDM times
            digits = lambda s: re.sub(r"\D", "", s)[2:]
            if digits(t["valid_from_utc"]) != official["from"] or digits(t["valid_to_utc"]) != official["to"]:
                raise ValueError(f"Validity mismatch for {key}")

        path, unresolved = [], []
        for tok in t["route"].split():
            pt = parse_token(tok)
            if pt is None:
                if tok in fixes:
                    pt = [fixes[tok]["lon"], fixes[tok]["lat"]]
                else:
                    unresolved.append(tok)
                    continue
            path.append(pt)

        levels = t["flight_levels"]
        if official and "levels" in official:
            levels = official["levels"]

        tracks.append(
            {
                "system": t["system"],
                "direction": t["direction"],
                "id": t["id"],
                "route": t["route"],
                "valid_from_utc": t["valid_from_utc"],
                "valid_to_utc": t["valid_to_utc"],
                "flight_levels": levels,
                "verified": source is not None,
                "official_source": source,
                "unresolved_fixes": unresolved,
                "path": [[round(x, 5), round(y, 5)] for x, y in unwrap(path)],
            }
        )

    out = {
        "date": "2026-11-29",
        "description": "Organized oceanic tracks (NAT-OTS and PACOTS) for 29 November 2026.",
        "sources": {
            "routes": "FAA track messages: NAT via nms.aim.faa.gov/nat; PACOTS westbound via KZAK TDM NOTAMs; PACOTS eastbound via flycharts.app relay (unverified).",
            "fixes": "FAA CIFP cycle 2612; UK AIP and Ireland AIP ENR 4.4 (AIRAC 26 Nov 2026).",
        },
        "tracks": tracks,
    }
    (HERE / "data" / "tracks.json").write_text(json.dumps(out, indent=1))

    for t in tracks:
        flag = "ok " if t["verified"] else "UNV"
        print(f"{flag} {t['system']:8} {t['direction']:9} {t['id']:>2}  pts={len(t['path']):2}  unresolved={t['unresolved_fixes']}")


if __name__ == "__main__":
    main()
