"""Build data/weather/storm-events-tx-fl.csv from NOAA's Storm Events Database bulk files.

NOAA NCEI publishes every recorded storm event (date, county or forecast zone, hail size, wind
gust, narrative) as yearly CSV files, public domain:
    https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/
    StormEvents_details-ftp_v1.0_d<YEAR>_c<CREATED>.csv.gz

This keeps the Texas and Florida events that matter to a property claim, so the extract is small
enough to commit. Download the yearly files yourself, then:

    python tools/noaa/extract.py <details-2024.csv.gz> <details-2025.csv.gz> ...
"""

from __future__ import annotations

import csv
import gzip
import sys
from datetime import datetime
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "weather" / "storm-events-tx-fl.csv"
STATES = {"TEXAS": "TX", "FLORIDA": "FL"}
KEEP = {
    "Hail", "Thunderstorm Wind", "High Wind", "Strong Wind", "Tornado", "Tropical Storm",
    "Hurricane (Typhoon)", "Tropical Depression", "Heavy Rain", "Flash Flood", "Flood",
    "Coastal Flood", "Storm Surge/Tide", "Lightning", "Wildfire", "Winter Storm", "Ice Storm",
    "Frost/Freeze", "Extreme Cold/Wind Chill", "Cold/Wind Chill", "Winter Weather",
}
FIELDS = ["event_id", "episode_id", "state", "area_type", "area", "event_type", "begin", "end",
          "magnitude", "magnitude_type", "damage_property", "lat", "lon", "narrative", "source_file"]


def when(s: str) -> str:
    # "01-JAN-24 00:00:00" -> "2024-01-01T00:00"
    return datetime.strptime(s, "%d-%b-%y %H:%M:%S").strftime("%Y-%m-%dT%H:%M")


def rows(path: Path):
    with gzip.open(path, "rt", encoding="latin-1", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["STATE"] not in STATES or r["EVENT_TYPE"] not in KEEP:
                continue
            text = " ".join((r["EVENT_NARRATIVE"] or r["EPISODE_NARRATIVE"] or "").split())
            yield {
                "event_id": r["EVENT_ID"], "episode_id": r["EPISODE_ID"], "state": STATES[r["STATE"]],
                "area_type": r["CZ_TYPE"], "area": r["CZ_NAME"].title(), "event_type": r["EVENT_TYPE"],
                "begin": when(r["BEGIN_DATE_TIME"]), "end": when(r["END_DATE_TIME"]),
                "magnitude": r["MAGNITUDE"], "magnitude_type": r["MAGNITUDE_TYPE"],
                "damage_property": r["DAMAGE_PROPERTY"], "lat": r["BEGIN_LAT"], "lon": r["BEGIN_LON"],
                "narrative": text if len(text) <= 240 else text[:239].rsplit(" ", 1)[0] + " …",
                "source_file": path.name,
            }


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    out = [r for p in argv for r in rows(Path(p))]
    out.sort(key=lambda r: (r["state"], r["begin"], int(r["event_id"])))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} events -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
