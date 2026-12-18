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

India uses the India Meteorological Department's own reports, by district: cyclone and heavy-
rainfall records taken by hand from IMD press releases and its annual cyclone review
(data/weather/imd-events-in.csv, each row citing its document and page). That file covers named
events only, so "no record" in India means only that the named events Golem holds don't match.

    python -m golem.weather TX Harris 2024-05-16 wind
    python -m golem.weather IN Chennai 2023-12-04 flood
"""

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path

WEATHER = Path(__file__).resolve().parents[1] / "data" / "weather"
DATA = WEATHER / "storm-events-tx-fl.csv"
FILES = (DATA, WEATHER / "imd-events-in.csv")
SOURCE = "NOAA NCEI Storm Events Database"
SOURCE_URL = "https://www.ncei.noaa.gov/stormevents/"
SOURCES = {
    "IN": ("IMD", "India Meteorological Department (RSMC New Delhi press releases; Mausam annual cyclone review)",
           "https://rsmcnewdelhi.imd.gov.in/"),
}


def source_for(state: str) -> tuple[str, str, str]:
    """(short name, full name, url) of the weather record for a state or country."""
    return SOURCES.get(state.upper(), ("NOAA", SOURCE, SOURCE_URL))

# NOAA event types that support each cause Golem knows.
WIND = {"Thunderstorm Wind", "High Wind", "Strong Wind", "Tornado", "Tropical Storm",
        "Hurricane (Typhoon)", "Tropical Depression"}
# IMD's terms: a cyclone by its class, rainfall by its 24-hour category.
IMD_RAIN = {"Heavy Rainfall", "Very Heavy Rainfall", "Extremely Heavy Rainfall"}
EVENTS_FOR_CAUSE: dict[str, set[str]] = {
    "hail": {"Hail"},
    "wind": WIND | {"Cyclone"},
    "cyclone": WIND | {"Cyclone"},
    "rain": WIND | {"Hail", "Heavy Rain", "Cyclone"} | IMD_RAIN,
    "lightning": {"Lightning"},
    "flood": {"Flash Flood", "Flood", "Heavy Rain"} | IMD_RAIN,
    "surface_water": {"Flash Flood", "Flood", "Heavy Rain"} | IMD_RAIN,
    "storm_surge": {"Storm Surge/Tide", "Coastal Flood", "Hurricane (Typhoon)", "Tropical Storm", "Cyclone"},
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
            if self.magnitude_type in ("kmph", "cm"):
                size = f", {m:g} {self.magnitude_type}"
            elif self.event_type == "Hail":
                size = f", {m:g} in. hail"
            elif self.magnitude_type.startswith(("E", "M")):
                size = f", {m:g} kt gust"
        where = {"C": f"{self.area} County", "D": f"{self.area} district"}.get(
            self.area_type, f"{self.area} (forecast zone)")
        who = "IMD record" if self.state == "IN" else "NOAA event"
        return f"{self.event_type}{size}, {where}, {self.begin:%Y-%m-%d %H:%M} ({who} {self.event_id})"


@dataclass
class WeatherCheck:
    status: str                       # corroborated | no_record | not_checked
    cause: str = ""
    county: str = ""
    date_of_loss: date | None = None
    window_days: int = 0
    events: list[Event] = field(default_factory=list)
    note: str = ""
    state: str = ""

    @property
    def source(self) -> str:
        return source_for(self.state)[0]

    @property
    def area(self) -> str:
        """'Harris County' or 'Chennai district'."""
        return f"{self.county} district" if self.state.upper() == "IN" else f"{self.county} County"

    @property
    def largest_hail(self) -> float | None:
        sizes = [float(e.magnitude) for e in self.events if e.event_type == "Hail" and e.magnitude]
        return max(sizes) if sizes else None

    def summary(self) -> str:
        if self.status == "not_checked":
            return f"Weather not checked: {self.note}"
        found = f"recorded {len(self.events)} matching event(s)" if self.events else "has no matching report"
        head = (f"{self.source} {found}"
                f" for {self.cause} in {self.area} within {self.window_days} day(s) of "
                f"{self.date_of_loss:%Y-%m-%d}.")
        if self.largest_hail:
            head += f" Largest hail reported: {self.largest_hail:g} in."
        return head + (f" {self.note}" if self.note else "")


@lru_cache(maxsize=1)
def _events() -> tuple[Event, ...]:
    out: list[Event] = []
    for path in FILES:
        if not path.exists():
            continue
        with path.open(encoding="utf-8", newline="") as fh:
            out += [Event(r["event_id"], r["state"], r["area_type"], r["area"], r["event_type"],
                          datetime.fromisoformat(r["begin"]), datetime.fromisoformat(r["end"]),
                          r["magnitude"], r["magnitude_type"], r["damage_property"], r["narrative"],
                          r["source_file"])
                    for r in csv.DictReader(fh)]
    return tuple(out)


def covered_years(state: str | None = None) -> tuple[int, int] | None:
    ev = [e for e in _events() if state is None or (e.state == "IN") == (state.upper() == "IN")]
    if not ev:
        return None
    return min(e.begin.year for e in ev), max(e.end.year for e in ev)


def _in_area(e: Event, county: str) -> bool:
    """A county event names the county; a zone event (hurricanes, high wind) names a forecast
    zone, which in Texas and Florida is usually the county or part of it ("Inland Harris")."""
    c = county.strip().lower().removesuffix(" county").removesuffix(" district")
    a = e.area.lower()
    if e.area_type in ("C", "D"):
        return a == c
    words = a.replace("/", " ").replace("-", " ").split()
    cw = c.split()
    return any(words[i:i + len(cw)] == cw for i in range(len(words) - len(cw) + 1))


def check(state: str, county: str | None, date_of_loss, cause: str | None, window_days: int = 3) -> WeatherCheck:
    """Look for NOAA events supporting `cause` in the county within `window_days` of the loss."""
    cause = cause or ""
    wc = WeatherCheck("not_checked", cause, county or "", None, window_days, state=state.upper())
    if cause not in EVENTS_FOR_CAUSE:
        wc.note = f"{cause or 'the cause'} is not a weather peril."
        return wc
    if not county:
        wc.note = ("No district in the file (location.district)." if state.upper() == "IN"
                   else "No county in the file (location.county).")
        return wc
    if not date_of_loss:
        wc.note = "No date of loss in the file."
        return wc
    d = date_of_loss if isinstance(date_of_loss, date) else date.fromisoformat(str(date_of_loss))
    wc.date_of_loss = d
    years = covered_years(state)
    if years is None:
        wc.note = f"No {wc.source} weather record is on this machine for {state.upper()}."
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
        wc.note = f"A {'district' if st == 'IN' else 'county'}-wide record; it does not show this house was hit."
    elif st == "IN":
        wc.status = "no_record"
        wc.note = ("Golem holds IMD records for named cyclones and extreme-rain days only, so this is "
                   "not a reason to deny: get the IMD district rainfall or a weather certificate before paying.")
    else:
        wc.status = "no_record"
        wc.note = ("NOAA reports are sparse, so this is not a reason to deny: get a weather report "
                   "for the address before paying.")
    return wc


def check_claim(claim: dict, window_days: int = 3) -> WeatherCheck:
    facts = claim.get("facts") or {}
    loc = claim.get("location") or {}
    state = str(claim.get("state", ""))
    area = loc.get("district") if state.upper() == "IN" else loc.get("county")
    return check(state, area, facts.get("date_of_loss"), facts.get("cause"), window_days)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        print(__doc__)
        return 2
    from golem.cli import utf8_console  # noqa: PLC0415
    utf8_console()
    state, county, day, cause = argv
    wc = check(state, county, day, cause)
    print(wc.summary())
    for e in wc.events[:10]:
        print("  -", e.describe())
        if e.narrative:
            print("    ", e.narrative)
    _, name, url = source_for(state)
    print(f"Source: {name}, {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
