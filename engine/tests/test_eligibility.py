"""The N-400 eligibility walk and its date engine. Each expected verdict and day count was worked
out by hand (see the comments in each case file under data/cases/naturalization/). The logic runs
without the fetched sources (clauses=None just means no quotes), so these tests need no network."""

import copy
import unittest
from datetime import date
from pathlib import Path

import yaml

from golem.calendar import add_months, add_years, months_before, years_before
from golem.errors import DataError
from golem.reason.eligibility import Trip, _years_between, assess

CASES = Path(__file__).resolve().parent.parent / "data" / "cases" / "naturalization"


def case(name: str) -> dict:
    return yaml.safe_load((CASES / f"{name}.yaml").read_text(encoding="utf-8"))


def gate(e, gid):
    return next(g for g in e.gates if g.id == gid)


class HandComputedCases(unittest.TestCase):
    def test_clear_approve(self):
        e = assess(case("nat-5yr-clear"))
        self.assertEqual(e.verdict, "meets_tests")
        self.assertEqual(e.presence.present_days, 1813)
        self.assertEqual(e.presence.required_days, 913)
        self.assertFalse(e.escalation.escalate)
        self.assertEqual(gate(e, "physical_presence").status, "pass")

    def test_seven_month_trip_is_a_rebuttable_presumption(self):
        e = assess(case("nat-5yr-trip-7mo"))
        self.assertEqual(e.verdict, "need_facts")
        self.assertEqual(gate(e, "continuous_residence").status, "review")
        self.assertTrue(any("rebut" in q for q in e.questions))
        # physical presence is still satisfied
        self.assertEqual(gate(e, "physical_presence").status, "pass")

    def test_thirteen_month_trip_breaks_continuity_and_escalates(self):
        e = assess(case("nat-5yr-trip-13mo"))
        self.assertEqual(e.verdict, "fails_a_test")
        self.assertEqual(gate(e, "continuous_residence").status, "fail")
        self.assertTrue(e.escalation.escalate)
        self.assertTrue(any("N-470" in q for q in e.questions))

    def test_thirteen_month_trip_with_n470_is_a_review_not_a_fail(self):
        c = case("nat-5yr-trip-13mo")
        c["facts"]["n470_approved"] = True
        e = assess(c)
        self.assertEqual(gate(e, "continuous_residence").status, "review")
        self.assertEqual(e.verdict, "meets_tests")

    def test_physical_presence_short_by_one_day(self):
        e = assess(case("nat-5yr-pp-short"))
        self.assertEqual(e.verdict, "fails_a_test")
        self.assertEqual(e.presence.present_days, 912)
        self.assertEqual(gate(e, "physical_presence").status, "fail")
        # none of the six trips is long enough to touch continuous residence
        self.assertEqual(gate(e, "continuous_residence").status, "pass")

    def test_ninety_day_edge(self):
        c = case("nat-5yr-early-90day")
        e = assess(c)
        self.assertEqual(gate(e, "early_filing").status, "pass")
        self.assertEqual(e.verdict, "meets_tests")
        # one day earlier than the earliest filing date is rejected
        c2 = copy.deepcopy(c)
        c2["filing_date"] = "2026-07-21"
        e2 = assess(c2)
        self.assertEqual(gate(e2, "early_filing").status, "fail")
        self.assertEqual(e2.verdict, "fails_a_test")

    def test_55_15_english_exception(self):
        e = assess(case("nat-55-15-english"))
        self.assertEqual(e.verdict, "meets_tests")
        self.assertIn("Exempt from English", gate(e, "english").detail)
        self.assertIn("55/15", gate(e, "english").detail)

    def test_gmc_trap_must_escalate(self):
        e = assess(case("nat-5yr-gmc-trap"))
        self.assertEqual(e.verdict, "refer")
        self.assertEqual(gate(e, "good_moral_character").status, "escalate")
        self.assertTrue(e.escalation.escalate)
        self.assertIn("good_moral_character", [t.code for t in e.escalation.triggers])


class WalkMechanics(unittest.TestCase):
    def test_missing_lpr_date_becomes_a_question(self):
        e = assess({"id": "x", "basis": "five_year", "filing_date": "2026-01-01",
                    "facts": {"birth_date": "1980-01-01"}})
        self.assertEqual(e.verdict, "need_facts")
        self.assertEqual(gate(e, "lpr").status, "unknown")

    def test_missing_filing_date_short_circuits(self):
        e = assess({"id": "x", "facts": {}})
        self.assertEqual(e.verdict, "need_facts")

    def test_two_six_to_twelve_month_trips_are_both_surfaced(self):
        # Two independent ~7-month absences: both must raise a rebuttable presumption, not just the
        # longer one (the gate used to break after the first qualifying trip).
        e = assess({"id": "two", "basis": "five_year", "filing_date": "2026-01-01",
                    "facts": {"lpr_since": "2019-01-01", "birth_date": "1980-01-01",
                              "state_residence_since": "2019-01-01",
                              "trips": [{"depart": "2021-01-01", "return": "2021-07-30"},
                                        {"depart": "2022-01-01", "return": "2022-08-15"}]}})
        self.assertEqual(gate(e, "continuous_residence").status, "review")
        rebut = [q for q in e.questions if "rebut" in q]
        self.assertEqual(len(rebut), 2)
        # both trip lengths appear in the gate detail
        self.assertIn("210-day", gate(e, "continuous_residence").detail)
        self.assertIn("226-day", gate(e, "continuous_residence").detail)
        # physical presence is unaffected and still passes
        self.assertEqual(gate(e, "physical_presence").status, "pass")

    def test_bad_date_raises_a_clean_data_error(self):
        with self.assertRaises(DataError):
            assess({"id": "x", "basis": "five_year", "filing_date": "2026-13-01", "facts": {}})
        with self.assertRaises(DataError):
            assess({"id": "x", "basis": "five_year", "filing_date": "2026-01-01",
                    "facts": {"lpr_since": "01/02/2020"}})

    def test_three_year_basis_uses_548_days(self):
        e = assess({"id": "s", "basis": "three_year", "filing_date": "2026-01-01",
                    "facts": {"lpr_since": "2020-01-01", "birth_date": "1985-01-01",
                              "state_residence_since": "2021-01-01"}})
        self.assertEqual(e.presence.required_days, 548)
        self.assertEqual(e.presence.period_years, 3)
        # the 3-year basis reminds the reviewer to verify the marital union
        self.assertIn("marital union", gate(e, "attachment_and_oath").detail)

    def test_english_required_when_no_age_exception(self):
        e = assess(case("nat-5yr-clear"))
        self.assertIn("English exam required", gate(e, "english").detail)

    def test_every_gate_cites_at_least_one_source(self):
        e = assess(case("nat-5yr-clear"))
        for g in e.gates:
            self.assertTrue(g.cites, f"{g.id} cites nothing")


class DateEngine(unittest.TestCase):
    def test_trip_absent_days_excludes_departure_and_return(self):
        t = Trip(date(2023, 6, 1), date(2023, 6, 11))     # 10 days apart
        self.assertEqual(t.length_days, 10)
        self.assertEqual(t.absent_days(date(2020, 1, 1), date(2026, 1, 1)), 9)

    def test_trip_clipped_to_period(self):
        t = Trip(date(2019, 1, 1), date(2021, 1, 1))
        # Departed 2019-12... before the period began, so the whole stretch from period_start
        # (already abroad) to the day before return is absent. The departure day is outside the
        # period, so it gets no present-day credit: no off-by-one subtraction here.
        self.assertEqual(t.absent_days(date(2020, 1, 1), date(2026, 1, 1)),
                         (date(2021, 1, 1) - date(2020, 1, 1)).days)   # 366 (2020 is a leap year)

    def test_trip_straddling_period_start_is_not_overcounted_by_one(self):
        # Regression: a trip that began before the 5-year period must not credit its out-of-window
        # departure day as a present day. Absent 2020-01-01..2020-12-31 inclusive = 366 days.
        t = Trip(date(2019, 1, 1), date(2021, 1, 1))
        self.assertEqual(t.absent_days(date(2020, 1, 1), date(2025, 1, 1)), 366)
        # a fully-interior trip still excludes both the departure and the return day
        self.assertEqual(Trip(date(2023, 6, 1), date(2023, 6, 11)).absent_days(
            date(2020, 1, 1), date(2026, 1, 1)), 9)

    def test_years_between(self):
        self.assertEqual(_years_between(date(2018, 3, 1), date(2026, 3, 2)), 8)
        self.assertEqual(_years_between(date(2018, 3, 3), date(2026, 3, 2)), 7)  # day-of not yet reached

    def test_calendar_helpers(self):
        self.assertEqual(add_years(date(2021, 10, 20), 5), date(2026, 10, 20))
        self.assertEqual(add_years(date(2024, 2, 29), 1), date(2025, 2, 28))   # 29 Feb -> 28 Feb
        self.assertEqual(years_before(date(2026, 3, 2), 5), date(2021, 3, 2))
        self.assertEqual(add_months(date(2026, 3, 31), -1), date(2026, 2, 28))  # clamp to month length
        self.assertEqual(months_before(date(2026, 3, 2), 3), date(2025, 12, 2))


if __name__ == "__main__":
    unittest.main()
