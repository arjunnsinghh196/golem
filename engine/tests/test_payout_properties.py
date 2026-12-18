"""Property-based tests for the payout maths (golem/payout).

These don't check specific numbers — the example-driven tests do that. They assert the invariants
that must hold for *every* claim: money stays exact to the cent, actual cash value is replacement
cost minus depreciation, you never pay below zero or above a limit, the holdback is never negative,
and the deductible is taken once and never for more than it is. A failure here is a real bug in the
settlement logic, found on an input nobody thought to write by hand.
"""

import importlib.util
import unittest
from decimal import Decimal

if importlib.util.find_spec("hypothesis") is None:   # optional dev dependency
    raise unittest.SkipTest("hypothesis is not installed; pip install '.[dev]'")

from hypothesis import given, settings
from hypothesis import strategies as st

from golem.payout import (
    CENT,
    LineItem,
    Policy,
    _apply_deductible,
    money,
    settle,
    straight_line_depreciation,
)

COVS = ["A", "B", "C", "D", "LO"]
SETTLES = ["acv", "rc_holdback", "rc_no_holdback"]


def is_cents(x: Decimal) -> bool:
    """True when x is an exact multiple of a cent (what money() guarantees)."""
    return x == x.quantize(CENT)


@st.composite
def line_items(draw):
    """A claim's estimate: valid line-item dicts for LineItem.from_dict."""
    n = draw(st.integers(min_value=1, max_value=6))
    items = []
    for _ in range(n):
        rcv = draw(st.integers(min_value=0, max_value=500_000))
        if draw(st.booleans()):                                  # flat depreciation, never over RCV
            dep: object = draw(st.integers(min_value=0, max_value=rcv))
        else:                                                    # straight-line from age/life
            dep = {"age": draw(st.integers(0, 40)), "life": draw(st.integers(1, 50))}
            if draw(st.booleans()):
                dep["max_percent"] = draw(st.integers(0, 100))
        items.append({
            "coverage": draw(st.sampled_from(COVS)),
            "item": "x",
            "rcv": rcv,
            "depreciation": dep,
            "recoverable": draw(st.booleans()),
        })
    return items


@st.composite
def policies(draw):
    covered = draw(st.lists(st.sampled_from(COVS), min_size=0, max_size=5, unique=True))
    limits = {c: draw(st.integers(0, 600_000)) for c in covered if draw(st.booleans())}
    settlement = {c: draw(st.sampled_from(SETTLES)) for c in covered if draw(st.booleans())}
    d = {
        "limits": limits,
        "settlement": settlement,
        "deductible": {"amount": draw(st.integers(0, 50_000))},
        "deductible_before_limit": draw(st.booleans()),
    }
    if draw(st.booleans()):
        d["deductible_applies_to"] = draw(st.permutations(["A", "B", "C"]))
    return d


class PayoutInvariants(unittest.TestCase):
    @settings(max_examples=300, deadline=None)
    @given(estimate=line_items(), policy=policies(),
           state=st.sampled_from([None, "TX", "FL"]),
           total_loss=st.booleans(),
           prior=st.integers(0, 200_000))
    def test_settlement_invariants(self, estimate, policy, state, total_loss, prior):
        pol = Policy.from_dict(policy)
        items = [LineItem.from_dict(i) for i in estimate]
        s = settle(pol, items, state=state, total_loss_dwelling=total_loss, prior_payments=prior)

        total_deductible_taken = Decimal(0)
        for c in s.coverages.values():
            self.assertEqual(c.acv, c.rcv - c.depreciation)          # ACV = RCV - depreciation
            self.assertGreaterEqual(c.rcv, c.depreciation)           # can't depreciate past RCV
            self.assertLessEqual(c.nonrecoverable, c.depreciation)
            self.assertGreaterEqual(c.pay_now, Decimal(0))           # never negative
            self.assertGreaterEqual(c.pay_full, Decimal(0))
            self.assertGreaterEqual(c.held_back, Decimal(0))         # pay_full >= pay_now
            if c.limit is not None:
                self.assertLessEqual(c.pay_now, c.limit)             # never above the limit
                self.assertLessEqual(c.pay_full, c.limit)
            for v in (c.rcv, c.depreciation, c.acv, c.pay_now, c.pay_full, c.deductible_now):
                self.assertTrue(is_cents(v))                         # money stays exact
            self.assertGreaterEqual(c.deductible_now, Decimal(0))
            total_deductible_taken += c.deductible_now

        self.assertLessEqual(total_deductible_taken, pol.deductible)  # the deductible, taken once
        self.assertEqual(s.pay_now, sum((c.pay_now for c in s.coverages.values()), Decimal(0)))
        self.assertGreaterEqual(s.held_back, Decimal(0))
        self.assertGreaterEqual(s.net_now, Decimal(0))
        self.assertLessEqual(s.net_now, s.pay_now)                    # prior payments only reduce
        self.assertEqual(s.net_now, max(Decimal(0), s.pay_now - money(prior)))

    @settings(max_examples=200, deadline=None)
    @given(estimate=line_items(), policy=policies())
    def test_settle_is_deterministic(self, estimate, policy):
        pol = Policy.from_dict(policy)
        items = [LineItem.from_dict(i) for i in estimate]
        a = settle(pol, items)
        b = settle(Policy.from_dict(policy), [LineItem.from_dict(i) for i in estimate])
        self.assertEqual(a.pay_now, b.pay_now)
        self.assertEqual(a.pay_full, b.pay_full)


class Depreciation(unittest.TestCase):
    @settings(max_examples=300, deadline=None)
    @given(rcv=st.integers(0, 1_000_000), age=st.integers(0, 60), life=st.integers(1, 60),
           cap=st.one_of(st.none(), st.integers(0, 100)))
    def test_bounds(self, rcv, age, life, cap):
        dep = straight_line_depreciation(rcv, age, life, cap)
        self.assertGreaterEqual(dep, Decimal(0))
        self.assertLessEqual(dep, money(rcv))               # never more than the replacement cost
        self.assertTrue(is_cents(dep))
        if cap is not None:
            self.assertLessEqual(dep, money(Decimal(rcv) * Decimal(cap) / 100) + CENT)

    @settings(max_examples=200, deadline=None)
    @given(rcv=st.integers(1, 1_000_000), life=st.integers(1, 60),
           ages=st.lists(st.integers(0, 60), min_size=2, max_size=2))
    def test_monotonic_in_age(self, rcv, life, ages):
        lo, hi = sorted(ages)
        self.assertLessEqual(straight_line_depreciation(rcv, lo, life),
                             straight_line_depreciation(rcv, hi, life))

    def test_zero_life_rejected(self):
        with self.assertRaises(ValueError):
            straight_line_depreciation(1000, 5, 0)


class ApplyDeductible(unittest.TestCase):
    @settings(max_examples=300, deadline=None)
    @given(bases=st.dictionaries(st.sampled_from(COVS),
                                 st.integers(0, 100_000).map(Decimal), max_size=5),
           deductible=st.integers(0, 150_000).map(Decimal),
           order=st.permutations(COVS))
    def test_takes_at_most_the_deductible(self, bases, deductible, order):
        taken = _apply_deductible(bases, deductible, order)
        self.assertLessEqual(sum(taken.values(), Decimal(0)), deductible)   # never over-charges
        for c, t in taken.items():
            self.assertGreaterEqual(t, Decimal(0))
            self.assertLessEqual(t, bases[c])                               # never past the basis


if __name__ == "__main__":
    unittest.main()
