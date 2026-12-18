"""Property-based tests for the deadline maths (golem/deadlines, golem/calendar).

The invariants that must hold for every claim, whatever the dates: the safe "act by" date is never
later than the legal "due" date and always lands on a business day, and the status and day counts
agree with each other. Plus the calendar's own guarantees. A failure is a real bug in the deadline
logic, found on dates nobody wrote by hand.
"""

import importlib.util
import unittest
from datetime import date, timedelta

if importlib.util.find_spec("hypothesis") is None:   # optional dev dependency
    raise unittest.SkipTest("hypothesis is not installed; pip install '.[dev]'")

from hypothesis import given, settings
from hypothesis import strategies as st

from golem import deadlines as dl
from golem.calendar import SAT, SUN, Calendar

DATES = st.dates(min_value=date(2024, 1, 1), max_value=date(2030, 12, 31))
AS_OF = st.dates(min_value=date(2024, 1, 1), max_value=date(2031, 12, 31))


def flag_names(rules: dict) -> list[str]:
    """Flag names the rules actually branch on, so generated flags can fire variants."""
    names: set[str] = set()
    for r in rules["deadlines"]:
        for v in r.get("variants", []):
            if "when" in v:
                names.add(v["when"])
        for key in ("only_if", "skip_if"):
            if r.get(key):
                names.add(r[key])
    cat = rules.get("catastrophe")
    if cat and "when" in cat:
        names.add(cat["when"])
    return sorted(names)


@st.composite
def claims(draw):
    state = draw(st.sampled_from(["TX", "FL"]))
    rules = dl.load_rules(state)
    events = {ev: draw(DATES) for ev in sorted(dl.known_events(rules)) if draw(st.booleans())}
    flags = {f: True for f in flag_names(rules) if draw(st.booleans())}
    claim = dl.Claim(id="P-1", state=state, events=events, flags=flags,
                     oir_extension_days=draw(st.integers(0, 30)))
    return claim, draw(AS_OF), rules


class DeadlineInvariants(unittest.TestCase):
    @settings(max_examples=400, deadline=None)
    @given(claims())
    def test_act_by_never_after_due_and_lands_on_a_business_day(self, triple):
        claim, as_of, rules = triple
        cal = Calendar(rules["calendar"])
        for d in dl.compute(claim, as_of):
            if d.due is None:
                self.assertIn(d.status, ("waiting", "not_applicable"))
                continue
            self.assertIsNotNone(d.act_by)
            self.assertLessEqual(d.act_by, d.due)            # the safe date is never later
            self.assertTrue(cal.is_business_day(d.act_by))   # and it's a working day

    @settings(max_examples=400, deadline=None)
    @given(claims())
    def test_status_and_day_counts_agree(self, triple):
        claim, as_of, _ = triple
        for d in dl.compute(claim, as_of):
            if d.status == "open":
                self.assertEqual(d.days_left, (d.due - as_of).days)
                self.assertGreaterEqual(d.days_left, 0)
                self.assertEqual(d.days_to_act, (d.act_by - as_of).days)
            elif d.status == "overdue":
                self.assertGreater(as_of, d.due)
                self.assertEqual(d.late_by, (as_of - d.due).days)
            elif d.status == "met":
                self.assertLessEqual(d.done_date, d.due)
            elif d.status == "missed":
                self.assertGreater(d.done_date, d.due)
                self.assertEqual(d.late_by, (d.done_date - d.due).days)


class CalendarProperties(unittest.TestCase):
    @settings(max_examples=300, deadline=None)
    @given(d=DATES, name=st.sampled_from(["tx", "weekends"]))
    def test_on_or_before_is_a_business_day_not_after_d(self, d, name):
        cal = Calendar(name)
        got = cal.on_or_before(d)
        self.assertLessEqual(got, d)
        self.assertTrue(cal.is_business_day(got))
        self.assertEqual(cal.on_or_before(got), got)              # idempotent

    @settings(max_examples=300, deadline=None)
    @given(start=DATES, n=st.integers(1, 40), name=st.sampled_from(["tx", "weekends"]))
    def test_add_business_days_lands_ahead_on_a_business_day(self, start, n, name):
        cal = Calendar(name)
        got = cal.add_business_days(start, n)
        self.assertGreater(got, start)
        self.assertTrue(cal.is_business_day(got))

    @settings(max_examples=200, deadline=None)
    @given(d=DATES)
    def test_weekends_are_never_business_days(self, d):
        if d.weekday() in (SAT, SUN):
            self.assertFalse(Calendar("tx").is_business_day(d))
            self.assertFalse(Calendar("weekends").is_business_day(d))

    def test_add_calendar_days_is_plain_addition(self):
        start = date(2027, 4, 18)
        self.assertEqual(Calendar("weekends").add(start, 60, "calendar"), start + timedelta(days=60))


if __name__ == "__main__":
    unittest.main()
