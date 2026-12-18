"""Day counting for claim deadlines.

Two calendars:
- "tx": Texas business days. A business day is any day except Saturday, Sunday, or a
  holiday recognized by the state (Tex. Ins. Code s. 542.051(1)). Holidays are the national
  and state holidays in Tex. Gov't Code s. 662.003(a) and (b).
- "weekends": Saturdays and Sundays only. Used for Florida, whose deadlines all count
  calendar days, so the calendar only affects the conservative "act by" date.

Texas "optional holidays" (s. 662.003(c): Rosh Hashanah, Yom Kippur, Good Friday) are counted
as business days. Counting more business days gives an earlier deadline, which is the safe side.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import cache

MON, TUE, WED, THU, FRI, SAT, SUN = range(7)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The nth given weekday of a month, e.g. the third Monday in January."""
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def last_weekday(year: int, month: int, weekday: int) -> date:
    """The last given weekday of a month, e.g. the last Monday in May."""
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


@cache
def texas_holidays(year: int) -> dict[date, str]:
    """National and state holidays from Tex. Gov't Code s. 662.003(a)-(b).

    The statute does not move a holiday that falls on a weekend, so neither do we.
    """
    thanksgiving = nth_weekday(year, 11, THU, 4)
    days = {
        # (a) national holidays
        date(year, 1, 1): "New Year's Day",
        nth_weekday(year, 1, MON, 3): "Martin Luther King, Jr., Day",
        nth_weekday(year, 2, MON, 3): "Presidents' Day",
        last_weekday(year, 5, MON): "Memorial Day",
        date(year, 7, 4): "Independence Day",
        nth_weekday(year, 9, MON, 1): "Labor Day",
        date(year, 11, 11): "Veterans Day",
        thanksgiving: "Thanksgiving Day",
        date(year, 12, 25): "Christmas Day",
        # (b) state holidays
        date(year, 1, 19): "Confederate Heroes Day",
        date(year, 3, 2): "Texas Independence Day",
        date(year, 4, 21): "San Jacinto Day",
        date(year, 6, 19): "Emancipation Day in Texas",
        date(year, 8, 27): "Lyndon Baines Johnson Day",
        thanksgiving + timedelta(days=1): "Friday after Thanksgiving",
        date(year, 12, 24): "December 24",
        date(year, 12, 26): "December 26",
    }
    return days


def add_months(d: date, months: int) -> date:
    """Shift a date by whole months, clamping the day to the target month's length
    (31 Jan + 1 month -> 28/29 Feb). Used for the naturalization month-based rules."""
    total = (d.year * 12 + (d.month - 1)) + months
    year, month = divmod(total, 12)
    month += 1
    # days in the target month
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    last_day = (nxt - timedelta(days=1)).day
    return date(year, month, min(d.day, last_day))


def add_years(d: date, years: int) -> date:
    """Shift a date by whole years (29 Feb -> 28 Feb in a non-leap year)."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:            # 29 February in a year that has none
        return d.replace(year=d.year + years, day=28)


def months_before(d: date, months: int) -> date:
    return add_months(d, -months)


def years_before(d: date, years: int) -> date:
    return add_years(d, -years)


class Calendar:
    """Knows which days are business days."""

    def __init__(self, name: str):
        if name not in ("tx", "weekends"):
            raise ValueError(f"unknown calendar {name!r}")
        self.name = name

    def holiday(self, d: date) -> str | None:
        if self.name == "tx":
            return texas_holidays(d.year).get(d)
        return None

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < SAT and self.holiday(d) is None

    def add_business_days(self, start: date, n: int) -> date:
        """The nth business day after `start` (the start day itself is not counted)."""
        d = start
        counted = 0
        while counted < n:
            d += timedelta(days=1)
            if self.is_business_day(d):
                counted += 1
        return d

    def on_or_before(self, d: date) -> date:
        """The last business day on or before `d`."""
        while not self.is_business_day(d):
            d -= timedelta(days=1)
        return d

    def add(self, start: date, days: int, unit: str) -> date:
        if unit == "calendar":
            return start + timedelta(days=days)
        if unit == "business":
            return self.add_business_days(start, days)
        raise ValueError(f"unknown unit {unit!r}")


WEEKENDS = Calendar("weekends")
