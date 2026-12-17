"""The practice claims, and the engine pieces they brought in: the deductible the walk picks, the
form's Coverage B special limits, and the senior-decision trigger on an intentional-loss denial.
Amounts were worked by hand from the TFPA form; if one fails, redo the sum before changing it."""

import unittest
from datetime import date
from decimal import Decimal as D

from golem import escalate as esc
from golem.eval import practice
from golem.payout import LineItem, Policy, choose_deductible, settle, settle_claim
from golem.reason.coverage import walk
from golem.workfile import _deductible_key, work_claim

FORM = "tfpa-ho-2024-10"
OK = {"sudden": True, "vacant_days": 0, "intentional": False}


def tx_policy(**kw):
    base = {"form": FORM, "limits": {"dwelling": 150000, "personal_property": 60000},
            "settlement": {"dwelling": "acv", "personal_property": "acv"},
            "deductibles": {"wind_hail": {"percent_of_A": 2}, "all_other": {"amount": 1000}}}
    base.update(kw)
    return base


def item(cov, rcv, dep=0, special=None, recoverable=True):
    return LineItem.from_dict({"coverage": cov, "item": "x", "rcv": rcv, "depreciation": dep,
                               "special_limit": special, "recoverable": recoverable})


class Deductible(unittest.TestCase):
    def test_picks_the_named_deductible(self):
        self.assertEqual(choose_deductible(tx_policy(), "wind_hail")["deductible"], {"percent_of_A": 2})
        self.assertEqual(choose_deductible(tx_policy(), "all_other")["deductible"], {"amount": 1000})

    def test_defaults_to_all_other_perils(self):
        self.assertEqual(choose_deductible(tx_policy(), None)["deductible"], {"amount": 1000})

    def test_single_deductible_policy_is_unchanged(self):
        p = {"deductible": {"amount": 500}}
        self.assertIs(choose_deductible(p, "wind_hail"), p)

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            choose_deductible(tx_policy(), "earthquake")

    def test_walk_choice_maps_back_to_the_policy_key(self):
        claim = {"policy": tx_policy()}
        hail = walk({"cause": "hail", **OK}, FORM, clauses={})
        fire = walk({"cause": "fire", **OK}, FORM, clauses={})
        self.assertEqual(_deductible_key(hail, claim), "wind_hail")
        self.assertEqual(_deductible_key(fire, claim), "all_other")
        self.assertIsNone(_deductible_key(None, claim))

    def test_hail_claim_takes_two_percent_of_a(self):
        claim = {"id": "t", "state": "TX", "facts": {"cause": "hail", **OK}, "policy": tx_policy(),
                 "estimate": [{"coverage": "dwelling", "item": "roof", "rcv": 10000}],
                 "events": {"notice_received": "2027-04-02", "acknowledged": "2027-04-03"}}
        wf = work_claim(claim, as_of=date(2027, 4, 5))
        self.assertEqual(wf.settlement.net_now, D("7000.00"))   # 10,000 - 2% of 150,000


class SpecialLimits(unittest.TestCase):
    def setUp(self):
        self.p = Policy.from_dict({**tx_policy(), "deductible": {"amount": 500}})

    def test_form_limits_are_loaded(self):
        self.assertEqual(self.p.special_limits["jewelry_theft"].amount, D("500.00"))
        self.assertEqual(self.p.special_limits["money"].clause, "I.coverage.special-limits-of-liability.1")

    def test_jewelry_and_cash_are_capped_per_category(self):
        s = settle(self.p, [item("C", 6800, special="jewelry_theft"), item("C", 400, special="money"),
                            item("C", 1000)])
        # 500 + 100 + 1,000 = 1,600, less the 500 deductible
        self.assertEqual(s.pay_now, D("1100.00"))
        self.assertTrue(any("$6,300.00 is not paid" in x for x in s.steps))

    def test_category_under_its_limit_is_paid_in_full(self):
        s = settle(self.p, [item("C", 2000, special="business")])
        self.assertEqual(s.pay_now, D("1500.00"))

    def test_cap_is_on_the_category_total_not_each_item(self):
        s = settle(self.p, [item("C", 1500, special="business"), item("C", 1500, special="business")])
        self.assertEqual(s.pay_now, D("2000.00"))   # 2,500 cap - 500

    def test_cap_applies_after_depreciation(self):
        s = settle(self.p, [item("C", 3000, dep=1000, special="business")])   # ACV 2,000 < 2,500
        self.assertEqual(s.pay_now, D("1500.00"))

    def test_replacement_cost_holdback_is_capped_too(self):
        p = Policy.from_dict({**tx_policy(), "deductible": {"amount": 0},
                              "settlement": {"personal_property": "rc_holdback"}})
        s = settle(p, [item("C", 1000, dep=400, special="jewelry_theft")])
        c = s.coverages["C"]
        self.assertEqual(c.pay_now, D("500.00"))    # ACV 600, capped at 500
        self.assertEqual(c.pay_full, D("500.00"))   # RC 1,000, capped at 500

    def test_unknown_category_is_refused(self):
        with self.assertRaises(ValueError):
            settle(self.p, [item("C", 100, special="art")])

    def test_policy_without_a_form_has_no_special_limits(self):
        p = Policy.from_dict({"limits": {"C": 50000}, "deductible": {"amount": 0}})
        with self.assertRaises(ValueError):
            settle(p, [item("C", 100, special="money")])

    def test_settle_claim_carries_it_through(self):
        claim = {"policy": tx_policy(), "estimate": [
            {"coverage": "personal_property", "item": "ring", "rcv": 3000, "special_limit": "jewelry_theft"}]}
        _, s = settle_claim(claim, "all_other")
        self.assertEqual(s.pay_now, D("0.00"))   # capped at 500, all of it under the 1,000 deductible


class SeniorDecision(unittest.TestCase):
    def test_intentional_loss_denial_goes_to_a_senior(self):
        w = walk({"cause": "fire", "sudden": True, "vacant_days": 0, "intentional": True}, FORM, clauses={})
        self.assertEqual(w.verdict, "not_covered")
        e = esc.assess(walk=w)
        self.assertTrue(e.escalate)
        t = next(t for t in e.triggers if t.code == "senior_decision")
        self.assertEqual(t.clauses, ["I.exclusions.8"])
        self.assertIn("innocent-insured", t.detail)

    def test_other_denials_do_not(self):
        w = walk({"cause": "fire", "sudden": True, "vacant_days": 90, "intentional": False}, FORM, clauses={})
        self.assertEqual(w.verdict, "not_covered")
        self.assertFalse(esc.assess(walk=w).escalate)


class PracticeSet(unittest.TestCase):
    """Golem against the practice claims in data/claims/practice/ (answers not adjuster-reviewed)."""

    @classmethod
    def setUpClass(cls):
        cls.results = practice.run()

    def test_there_are_at_least_ninety(self):
        self.assertGreaterEqual(len(self.results), 90)

    def test_every_claim_agrees(self):
        diffs = {r.claim_id: r.problems for r in self.results if not r.ok}
        self.assertEqual(diffs, {})

    def test_answers_are_complete(self):
        for c in practice.load():
            a = c["answer"]
            with self.subTest(claim=c["id"]):
                self.assertIn(a["decision"], ("pay", "pay_in_part", "deny", "need_more_info"))
                self.assertTrue(a["reasoning"] and a["clauses"])
                self.assertIsNone(c["review"]["reviewed_on"])   # nobody licensed has signed these off
                if a["decision"] in ("pay", "pay_in_part"):
                    self.assertIsNotNone(a["amount"])
                if a["decision"] == "need_more_info":
                    self.assertTrue(a["missing_documents"])


if __name__ == "__main__":
    unittest.main()
