"""Coverage walk on the TFPA Homeowners Policy. Each expected verdict was reasoned from the form
text by hand; the map's clause addresses are checked against the parsed form when it's present."""

import unittest

from golem.ingest.policy import load
from golem.reason.coverage import load_map, map_clauses, walk

FORM = "tfpa-ho-2024-10"


def run(**facts):
    return walk(facts, FORM, clauses={})   # no quotes needed to decide


class Perils(unittest.TestCase):
    def test_wind_opening_lets_rain_in(self):
        w = run(cause="rain", wind_opening=True, sudden=True, vacant_days=0, intentional=False)
        self.assertEqual(w.verdict, "covered")
        self.assertEqual(w.peril, "Windstorm and Hail")
        self.assertEqual(w.deductible, "I.deductibles.deductible-clause-1-windstorm-or-hail")
        self.assertEqual(w.confirm, [])

    def test_rain_without_an_opening(self):
        w = run(cause="rain", wind_opening=False, sudden=True)
        self.assertEqual(w.verdict, "not_covered")
        self.assertIn("I.perils.3.b", [s.clause for s in w.steps if s.outcome == "fails"])

    def test_rain_opening_unknown_asks(self):
        w = run(cause="rain", sudden=True)
        self.assertEqual(w.verdict, "need_facts")
        self.assertTrue(any("opening" in q for q in w.questions))

    def test_burst_pipe_is_not_a_listed_peril(self):
        w = run(cause="plumbing_leak", sudden=True)
        self.assertEqual(w.verdict, "not_covered")
        cited = [s.clause for s in w.steps]
        self.assertIn("I.perils.4.a", cited)
        self.assertIn("I.perils.4.c", cited)
        self.assertEqual(w.questions, [])

    def test_fire_uses_the_all_other_perils_deductible(self):
        w = run(cause="fire", sudden=True, vacant_days=0, intentional=False)
        self.assertEqual(w.verdict, "covered")
        self.assertEqual(w.deductible, "I.deductibles.deductible-clause-2-all-other-perils")

    def test_gradual_damage(self):
        self.assertEqual(run(cause="hail", sudden=False).verdict, "not_covered")
        self.assertEqual(run(cause="roof_wear").verdict, "not_covered")

    def test_no_cause_asks_for_it(self):
        w = run()
        self.assertEqual(w.verdict, "need_facts")
        self.assertTrue(w.questions[0].startswith("What caused"))

    def test_unknown_cause_is_an_error(self):
        with self.assertRaises(ValueError):
            run(cause="meteor")


class Exclusions(unittest.TestCase):
    def test_flood(self):
        w = run(cause="flood", sudden=True)
        self.assertEqual(w.verdict, "not_covered")
        # Flood is not a listed peril, and the flood exclusion names it too: both are cited.
        clauses = [s.clause for s in w.steps]
        self.assertIn("I.perils", clauses)
        self.assertIn("I.exclusions.1.b", clauses)
        self.assertEqual(w.steps[-1].outcome, "fails")

    def test_flood_then_theft_gives_the_theft_back(self):
        # I.exclusions.1.b: "We do cover ensuing loss by the perils of Theft or attempted Theft."
        w = run(cause="flood", sudden=True, damaged=["personal_property"], ensuing=["theft"])
        self.assertEqual(w.verdict, "partly_covered")
        self.assertIn("I.exclusions.1.b", [s.clause for s in w.steps])

    def test_vacant_more_than_60_days(self):
        w = run(cause="hail", sudden=True, vacant_days=75)
        self.assertEqual(w.verdict, "not_covered")
        self.assertIn("I.exclusions.9", [s.clause for s in w.steps])

    def test_vacant_exactly_60_days_is_not_excluded(self):
        self.assertEqual(run(cause="hail", sudden=True, vacant_days=60, intentional=False).verdict, "covered")

    def test_unknown_vacancy_becomes_a_check(self):
        w = run(cause="hail", sudden=True)
        self.assertEqual(w.verdict, "covered")
        self.assertTrue(any("vacant" in q for q in w.confirm))
        self.assertTrue(any("on purpose" in q for q in w.confirm))

    def test_power_surge_with_ensuing_fire(self):
        w = run(cause="power_surge", sudden=True, ensuing=["fire"])
        # The surge damage itself is not covered (not a listed peril; I.exclusions.1.a), but
        # I.exclusions.1 says these exclusions "do not apply to an ensuing loss caused by fire".
        self.assertEqual(w.verdict, "partly_covered")
        clauses = [s.clause for s in w.steps]
        self.assertIn("I.exclusions.1.a", clauses)
        self.assertIn("I.exclusions.1", clauses)

    def test_power_surge_alone_is_not_covered(self):
        w = run(cause="power_surge", sudden=True)
        self.assertEqual(w.verdict, "not_covered")
        self.assertIn("I.exclusions.1.a", [s.clause for s in w.steps])

    def test_lightning_is_not_the_electrical_exclusion(self):
        self.assertEqual(run(cause="lightning", sudden=True, vacant_days=0, intentional=False).verdict, "covered")

    def test_vandalism_by_a_tenant(self):
        self.assertEqual(run(cause="vandalism", sudden=True, by_resident=True).verdict, "not_covered")


class Limits(unittest.TestCase):
    def test_mold_after_covered_rain(self):
        w = run(cause="rain", wind_opening=True, sudden=True, mold=True, vacant_days=0, intentional=False)
        self.assertEqual(w.verdict, "covered")
        self.assertTrue(any("mold" in x and "I.exclusions.6" in x for x in w.limits))

    def test_settles_at_actual_cash_value(self):
        w = run(cause="hail", sudden=True, vacant_days=0, intentional=False)
        self.assertIn("actual cash value", w.settlement)
        self.assertIn("I.conditions.4", w.settlement)


@unittest.skipIf(load(FORM) is None, "TFPA form not fetched (python -m golem.ingest.policy fetch tfpa-ho-2024-10)")
class AgainstTheForm(unittest.TestCase):
    def test_every_cited_clause_exists(self):
        clauses = load(FORM)
        missing = sorted(a for a in map_clauses(load_map(FORM)) if a not in clauses)
        self.assertEqual(missing, [])

    def test_quotes_come_from_the_form(self):
        w = walk({"cause": "rain", "wind_opening": False, "sudden": True}, FORM)
        carve = next(s for s in w.steps if s.clause == "I.perils.3.b")
        self.assertIn("unless the direct force of wind or hail makes an opening", carve.quote)


if __name__ == "__main__":
    unittest.main()
