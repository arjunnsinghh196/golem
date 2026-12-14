"""Payout tests. Every amount was worked out by hand. If one fails, re-do the sum on paper
before changing the expected value."""

import unittest
from decimal import Decimal as D

from golem.payout import LineItem, Policy, check_initial_payment, render, settle, straight_line_depreciation


def policy(**kw):
    base = {
        "limits": {"A": 350000, "B": 35000, "C": 175000, "D": 70000},
        "settlement": {"A": "rc_holdback", "B": "rc_holdback", "C": "acv"},
        "deductible": {"amount": 1000},
    }
    base.update(kw)
    return Policy.from_dict(base)


def item(cov, rcv, dep=0, recoverable=True, desc="x"):
    return LineItem.from_dict({"coverage": cov, "item": desc, "rcv": rcv, "depreciation": dep, "recoverable": recoverable})


class Basics(unittest.TestCase):
    def test_replacement_cost_with_holdback(self):
        s = settle(policy(), [item("A", 10000, 2500)])
        a = s.coverages["A"]
        self.assertEqual(a.acv, D("7500.00"))
        self.assertEqual(a.pay_now, D("6500.00"))  # 7,500 - 1,000
        self.assertEqual(a.pay_full, D("9000.00"))  # 10,000 - 1,000
        self.assertEqual(s.held_back, D("2500.00"))

    def test_actual_cash_value_settlement(self):
        s = settle(policy(settlement={"A": "acv"}), [item("A", 10000, 2500)])
        self.assertEqual(s.pay_now, D("6500.00"))
        self.assertEqual(s.pay_full, D("6500.00"))
        self.assertEqual(s.held_back, D("0.00"))

    def test_non_recoverable_depreciation_is_never_paid(self):
        s = settle(policy(deductible={"amount": 500}), [
            item("A", 8000, 2000),
            item("A", 2000, 1000, recoverable=False),
        ])
        self.assertEqual(s.coverages["A"].acv, D("7000.00"))
        self.assertEqual(s.pay_now, D("6500.00"))  # 7,000 - 500
        self.assertEqual(s.pay_full, D("8500.00"))  # 10,000 - 1,000 non-recoverable - 500
        self.assertEqual(s.held_back, D("2000.00"))

    def test_prior_payments(self):
        s = settle(policy(), [item("A", 10000, 2500)], prior_payments=3000)
        self.assertEqual(s.net_now, D("3500.00"))

    def test_loss_below_deductible(self):
        s = settle(policy(), [item("A", 800, 100)])
        self.assertEqual(s.pay_now, D("0.00"))
        self.assertEqual(s.pay_full, D("0.00"))
        self.assertTrue(any("less than the deductible" in x for x in s.steps))


class Deductible(unittest.TestCase):
    def test_deductible_spills_to_the_next_coverage(self):
        s = settle(policy(settlement={"A": "rc_holdback", "C": "rc_no_holdback"}), [
            item("A", 600, 100),
            item("C", 3000, 1000),
        ])
        # Now: A's ACV of 500 absorbs 500; the other 500 comes off C's 3,000.
        self.assertEqual(s.coverages["A"].pay_now, D("0.00"))
        self.assertEqual(s.coverages["C"].pay_now, D("2500.00"))
        # Once work is done: A's 600 absorbs 600; 400 comes off C.
        self.assertEqual(s.coverages["C"].pay_full, D("2600.00"))
        self.assertEqual(s.pay_full, D("2600.00"))
        self.assertEqual(s.held_back, D("100.00"))

    def test_percentage_deductible(self):
        p = policy(limits={"A": 300000}, deductible={"percent_of_A": 2})
        self.assertEqual(p.deductible, D("6000.00"))
        s = settle(p, [item("A", 40000, 8000)])
        self.assertEqual(s.pay_now, D("26000.00"))  # 32,000 - 6,000
        self.assertEqual(s.pay_full, D("34000.00"))  # 40,000 - 6,000

    def test_loss_of_use_not_in_deductible_order(self):
        s = settle(policy(settlement={"A": "acv", "D": "acv"}), [item("D", 2500), item("A", 5000)])
        self.assertEqual(s.coverages["D"].pay_now, D("2500.00"))
        self.assertEqual(s.coverages["A"].pay_now, D("4000.00"))


class Limits(unittest.TestCase):
    def test_deductible_then_limit(self):
        s = settle(policy(limits={"B": 20000}, settlement={"B": "acv"}), [item("B", 25000)])
        self.assertEqual(s.pay_now, D("20000.00"))  # min(25,000 - 1,000, 20,000)
        self.assertTrue(s.coverages["B"].capped)

    def test_limit_then_deductible(self):
        s = settle(policy(limits={"B": 20000}, settlement={"B": "acv"}, deductible_before_limit=False),
                   [item("B", 25000)])
        self.assertEqual(s.pay_now, D("19000.00"))  # min(25,000, 20,000) - 1,000

    def test_law_and_ordinance_percentage_limit(self):
        p = policy(limits={"A": 300000}, settlement={"LO": "rc_no_holdback"}, law_and_ordinance_percent=25)
        self.assertEqual(p.limits["LO"], D("75000.00"))
        s = settle(p, [item("LO", 100000)])
        self.assertEqual(s.pay_now, D("75000.00"))  # not in the deductible order; capped at 25% of A


class Florida(unittest.TestCase):
    def test_total_loss_paid_without_holdback(self):
        p = policy(limits={"A": 280000}, deductible={"amount": 2000})
        s = settle(p, [item("A", 300000, 60000)], state="FL", total_loss_dwelling=True)
        self.assertEqual(s.pay_now, D("280000.00"))  # 300,000 - 2,000, capped at 280,000
        self.assertEqual(s.held_back, D("0.00"))

    def test_total_loss_elsewhere_keeps_policy_holdback(self):
        p = policy(limits={"A": 280000}, deductible={"amount": 2000})
        s = settle(p, [item("A", 300000, 60000)], state="TX", total_loss_dwelling=True)
        self.assertEqual(s.pay_now, D("238000.00"))  # 240,000 - 2,000
        self.assertEqual(s.pay_full, D("280000.00"))

    def test_first_payment_must_be_at_least_acv_less_deductible(self):
        p = policy(limits={"A": 300000}, deductible={"percent_of_A": 2})
        s = settle(p, [item("A", 40000, 8000)], state="FL")
        self.assertEqual(check_initial_payment(s, 26000, "FL"), [])
        issues = check_initial_payment(s, 20000, "FL")
        self.assertEqual(len(issues), 1)
        self.assertIn("627.7011(3)(a)", issues[0])
        self.assertEqual(check_initial_payment(s, 20000, "TX"), [])


class Depreciation(unittest.TestCase):
    def test_straight_line(self):
        self.assertEqual(straight_line_depreciation(12000, 10, 20), D("6000.00"))

    def test_capped(self):
        self.assertEqual(straight_line_depreciation(12000, 10, 20, max_percent=40), D("4800.00"))

    def test_older_than_life(self):
        self.assertEqual(straight_line_depreciation(5000, 30, 20), D("5000.00"))

    def test_rounds_to_the_cent(self):
        self.assertEqual(straight_line_depreciation(1000, 1, 3), D("333.33"))

    def test_from_age_and_life_in_an_estimate(self):
        it = LineItem.from_dict({"coverage": "dwelling", "item": "roof", "rcv": 12000,
                                 "depreciation": {"age": 10, "life": 20}})
        self.assertEqual(it.coverage, "A")
        self.assertEqual(it.depreciation, D("6000.00"))


class BadInput(unittest.TestCase):
    def test_depreciation_above_cost(self):
        with self.assertRaises(ValueError):
            item("A", 100, 200)

    def test_unknown_coverage(self):
        with self.assertRaises(ValueError):
            item("Z", 100)

    def test_unknown_settlement(self):
        with self.assertRaises(ValueError):
            policy(settlement={"A": "replacement"})


class CoverageLabels(unittest.TestCase):
    def test_default_labels_are_iso(self):
        p = policy()
        self.assertEqual(p.coverage_labels["C"], "Coverage C (personal property)")

    def test_form_relabels_personal_property(self):
        # The TFPA form calls personal property "Coverage B", not the ISO "Coverage C".
        p = policy(form="tfpa-ho-2024-10")
        self.assertEqual(p.coverage_labels["C"], "Coverage B (personal property)")
        self.assertEqual(p.coverage_labels["B"], "Coverage A (other structures)")
        self.assertEqual(p.coverage_labels["A"], "Coverage A (dwelling)")

    def test_label_shows_in_the_rendered_table(self):
        s = settle(policy(form="tfpa-ho-2024-10", settlement={"C": "acv"}), [item("C", 900, 270)])
        out = render({"id": "T"}, s)
        self.assertIn("Coverage B (personal property)", out)
        self.assertNotIn("Coverage C", out)

    def test_inline_override_wins_and_accepts_aliases(self):
        p = policy(form="tfpa-ho-2024-10", coverage_labels={"personal_property": "Contents"})
        self.assertEqual(p.coverage_labels["C"], "Contents")

    def test_labels_do_not_change_the_maths(self):
        items = [item("A", 10000, 2500), item("C", 900, 270)]
        plain = settle(policy(), items)
        labelled = settle(policy(form="tfpa-ho-2024-10"), items)
        self.assertEqual(plain.pay_now, labelled.pay_now)
        self.assertEqual(plain.pay_full, labelled.pay_full)

    def test_unknown_coverage_label_raises(self):
        with self.assertRaises(ValueError):
            policy(coverage_labels={"Z": "nope"})


if __name__ == "__main__":
    unittest.main()
