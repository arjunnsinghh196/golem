"""Check a claimed storm against NOAA's record of storms for that county and date.

Adjusters check the weather before paying a wind or hail claim: was there hail in that county
that day, and how big? This answers from NOAA's Storm Events Database (public domain), which
Golem keeps as an extract for Texas and Florida (data/weather/storm-events-tx-fl.csv, built by
tools/noaa/extract.py).

What it says, and what it doesn't:
  corroborated  NOAA recorded a matching event in the county (or a forecast zone named for it)
                within the window. It doesn't prove this house was hit.
  no_record     NOAA recorded nothing matching. Storm reports are sparse (small hail often
                goes unreported), so this is a reason to get a weather report, never to deny.
  not_checked   The cause isn't weather, the county or date is missing, or the date is outside
                the years the extract covers.

    python -m golem.weather TX Harris 2024-05-16 wind
"""

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "weather" / "storm-events-tx-fl.csv"
SOURCE = "NOAA NCEI Storm Events Database"
SOURCE_URL = "https://www.ncei.noaa.gov/stormevents/"

# NOAA event types that support each cause Golem knows.
WIND = {"Thunderstorm Wind", "High Wind", "Strong Wind", "Tornado", "Tropical Storm",
        "Hurricane (Typhoon)", "Tropical Depression"}
EVENTS_FOR_CAUSE: dict[str, set[str]] = {
    "hail": {"Hail"},
    "wind": WIND,
    "rain": WIND | {"Hail", "Heavy Rain"},
    "lightning": {"Lightning"},
    "flood": {"Flash Flood", "Flood", "Heavy Rain"},
    "surface_water": {"Flash Flood", "Flood", "Heavy Rain"},
    "storm_surge": {"Storm Surge/Tide", "Coastal Flood", "Hurricane (Typhoon)", "Tropical Storm"},
    "freezing": {"Winter Storm", "Ice Storm", "Frost/Freeze", "Extreme Cold/Wind Chill",
                 "Cold/Wind Chill", "Winter Weather"},
}


@dataclass(frozen=True)
class Event:
    event_id: str
    state: str
    area_type: str     # C county, Z forecast zone
    area: str
    event_type: str
    begin: datetime
    end: datetime
    magnitude: str
    magnitude_type: str
    damage_property: str
    narrative: str
    source_file: str

    def describe(self) -> str:
        size = ""
        if self.magnitude:
            m = float(self.magnitude)
            size = f", {m:g} in. hail" if self.event_type == "Hail" else (
                f", {m:g} kt gust" if self.magnitude_type.startswith(("E", "M")) else "")
        where = f"{self.area} County" if self.area_type == "C" else f"{self.area} (forecast zone)"
        return f"{self.event_type}{size}, {where}, {self.begin:%Y-%m-%d %H:%M} (NOAA event {self.event_id})"


@dataclass
class WeatherCheck:
    status: str                       # corroborated | no_record | not_checked
    cause: str = ""
    county: str = ""
    date_of_loss: date | None = None
    window_days: int = 0
    events: list[Event] = field(default_factory=list)
    note: str = ""

    @property
    def largest_hail(self) -> float | None:
        sizes = [float(e.magnitude) for e in self.events if e.event_type == "Hail" and e.magnitude]
        return max(sizes) if sizes else None

    def summary(self) -> str:
        if self.status == "not_checked":
            return f"Weather not checked: {self.note}"
        found = f"recorded {len(self.events)} matching event(s)" if self.events else "has no matching report"
        head = (f"NOAA {found}"
                f" for {self.cause} in {self.county} County within {self.window_days} day(s) of "
                f"{self.date_of_loss:%Y-%m-%d}.")
        if self.largest_hail:
            head += f" Largest hail reported: {self.largest_hail:g} in."
        return head + (f" {self.note}" if self.note else "")


@lru_cache(maxsize=1)
def _events() -> tuple[Event, ...]:
    if not DATA.exists():
        return ()
    with DATA.open(encoding="utf-8", newline="") as fh:
        return tuple(
            Event(r["event_id"], r["state"], r["area_type"], r["area"], r["event_type"],
                  datetime.fromisoformat(r["begin"]), datetime.fromisoformat(r["end"]),
                  r["magnitude"], r["magnitude_type"], r["damage_property"], r["narrative"], r["source_file"])
            for r in csv.DictReader(fh))


def covered_years() -> tuple[int, int] | None:
    ev = _events()
    if not ev:
        return None
    return min(e.begin.year for e in ev), max(e.end.year for e in ev)


def _in_area(e: Event, county: str) -> bool:
    """A county event names the county; a zone event (hurricanes, high wind) names a forecast
    zone, which in Texas and Florida is usually the county or part of it ("Inland Harris")."""
    c = county.strip().lower().removesuffix(" county")
    a = e.area.lower()
    if e.area_type == "C":
        return a == c
    words = a.replace("/", " ").replace("-", " ").split()
    cw = c.split()
    return any(words[i:i + len(cw)] == cw for i in range(len(words) - len(cw) + 1))


def check(state: str, county: str | None, date_of_loss, cause: str | None, window_days: int = 3) -> WeatherCheck:
    """Look for NOAA events supporting `cause` in the county within `window_days` of the loss."""
    cause = cause or ""
    wc = WeatherCheck("not_checked", cause, county or "", None, window_days)
    if cause not in EVENTS_FOR_CAUSE:
        wc.note = f"{cause or 'the cause'} is not a weather peril."
        return wc
    if not county:
        wc.note = "No county in the file (location.county)."
        return wc
    if not date_of_loss:
        wc.note = "No date of loss in the file."
        return wc
    d = date_of_loss if isinstance(date_of_loss, date) else date.fromisoformat(str(date_of_loss))
    wc.date_of_loss = d
    years = covered_years()
    if years is None:
        wc.note = f"The NOAA extract ({DATA.name}) is missing."
        return wc
    if not years[0] <= d.year <= years[1]:
        wc.note = f"The extract covers {years[0]}–{years[1]}; get a weather report for {d.year}."
        return wc
    st = state.upper()
    lo, hi = d - timedelta(days=window_days), d + timedelta(days=window_days)
    want = EVENTS_FOR_CAUSE[cause]
    wc.events = [e for e in _events()
                 if e.state == st and e.event_type in want and _in_area(e, county)
                 and e.begin.date() <= hi and e.end.date() >= lo]
    wc.events.sort(key=lambda e: (abs((e.begin.date() - d).days), e.begin))
    if wc.events:
        wc.status = "corroborated"
        wc.note = "A county-wide record; it does not show this house was hit."
    else:
        wc.status = "no_record"
        wc.note = ("NOAA reports are sparse, so this is not a reason to deny: get a weather report "
                   "for the address before paying.")
    return wc


def check_claim(claim: dict, window_days: int = 3) -> WeatherCheck:
    facts = claim.get("facts") or {}
    loc = claim.get("location") or {}
    return check(str(claim.get("state", "")), loc.get("county"), facts.get("date_of_loss"),
                 facts.get("cause"), window_days)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        print(__doc__)
        return 2
    state, county, day, cause = argv
    wc = check(state, county, day, cause)
    print(wc.summary())
    for e in wc.events[:10]:
        print("  -", e.describe())
        if e.narrative:
            print("    ", e.narrative)
    print(f"Source: {SOURCE}, {SOURCE_URL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
