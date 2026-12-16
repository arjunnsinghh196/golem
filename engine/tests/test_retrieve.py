"""Clause retrieval over the TFPA form. The retrieved clauses are a subset of the coverage map's,
so they're checked against the parsed form the same way the map is."""

import unittest

from golem.ingest.policy import load
from golem.retrieve import (APPLIES, MAY_APPLY, NOT_APPLIES, clause_ids, open_facts, triggered)

FORM = "tfpa-ho-2024-10"


def hits(**facts):
    return triggered(facts, FORM, clauses={})   # no quotes needed


def by_kind(hs, kind):
    return [h for h in hs if h.kind == kind]


class Triggered(unittest.TestCase):
    def test_peril_for_the_cause_applies(self):
        perils = by_kind(hits(cause="fire", sudden=True), "peril")
        self.assertEqual(len(perils), 1)
        self.assertEqual(perils[0].clause, "I.perils.1")
        self.assertEqual(perils[0].state, APPLIES)

    def test_property_defaults_to_dwelling(self):
        prop = by_kind(hits(cause="fire"), "property")
        self.assertEqual([p.label for p in prop], ["dwelling"])

    def test_named_damage_is_listed(self):
        prop = by_kind(hits(cause="fire", damaged=["dwelling", "personal_property"]), "property")
        self.assertEqual({p.label for p in prop}, {"dwelling", "personal property"})

    def test_unknown_exclusion_fact_is_may_apply(self):
        # vacant_days not given -> the vacancy exclusion could apply, and asks for the fact.
        excl = {h.label: h for h in by_kind(hits(cause="fire"), "exclusion")}
        self.assertEqual(excl["Vacant more than 60 days"].state, MAY_APPLY)
        self.assertIn("vacant_days", excl["Vacant more than 60 days"].missing)

    def test_met_exclusion_applies(self):
        excl = {h.label: h for h in by_kind(hits(cause="fire", intentional=True), "exclusion")}
        self.assertEqual(excl["Intentional loss"].state, APPLIES)

    def test_ruled_out_exclusion_is_dropped_by_default(self):
        labels = [h.label for h in by_kind(hits(cause="fire", intentional=False), "exclusion")]
        self.assertNotIn("Intentional loss", labels)

    def test_ruled_out_exclusion_kept_with_include_off(self):
        hs = triggered({"cause": "fire", "intentional": False}, FORM, clauses={}, include_off=True)
        excl = {h.label: h for h in by_kind(hs, "exclusion")}
        self.assertEqual(excl["Intentional loss"].state, NOT_APPLIES)

    def test_wind_hail_deductible_for_wind(self):
        ded = by_kind(hits(cause="wind", wind_opening=True), "deductible")[0]
        self.assertEqual(ded.clause, "I.deductibles.deductible-clause-1-windstorm-or-hail")

    def test_all_other_deductible_for_fire(self):
        ded = by_kind(hits(cause="fire"), "deductible")[0]
        self.assertEqual(ded.clause, "I.deductibles.deductible-clause-2-all-other-perils")

    def test_settlement_and_duties_always_present(self):
        hs = hits(cause="fire")
        self.assertTrue(by_kind(hs, "settlement"))
        self.assertTrue(by_kind(hs, "duty"))

    def test_no_peril_cause_cites_where_the_form_mentions_it(self):
        clauses = clause_ids(by_kind(hits(cause="plumbing_leak"), "peril"))
        self.assertIn("I.perils.4.a", clauses)
        self.assertIn("I.perils.4.c", clauses)

    def test_open_facts_are_questions(self):
        qs = open_facts(hits(cause="fire"))
        self.assertTrue(any("vacant" in q.lower() for q in qs))

    def test_unknown_cause_rejected(self):
        with self.assertRaises(ValueError):
            hits(cause="meteor")


class ClausesExist(unittest.TestCase):
    """Every clause retrieval points at must be a real address in the parsed form."""

    def test_retrieved_clauses_are_in_the_form(self):
        clauses = load(FORM)
        if clauses is None:
            self.skipTest("form text not on this machine")
        for facts in ({"cause": "fire", "intentional": True},
                      {"cause": "rain", "wind_opening": False},
                      {"cause": "plumbing_leak"}):
            hs = triggered(facts, FORM, include_off=True)
            for addr in clause_ids(hs):
                self.assertIn(addr, clauses, f"{addr} not in the parsed form (facts={facts})")


if __name__ == "__main__":
    unittest.main()
