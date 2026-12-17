"""The golden eval set is a regression gate: the whole bundled set must pass, and the scorer must
actually catch a wrong answer (so a green run means something)."""

import unittest
from pathlib import Path

from golem.eval import golden


class GoldenSet(unittest.TestCase):
    def setUp(self):
        self.data = golden.load_golden(golden.GOLDEN)

    def test_bundled_set_passes(self):
        results = golden.run(self.data)
        self.assertTrue(results, "golden set has no cases")
        failed = [f"{r.case_id}: {r.failures}" for r in results if not r.ok]
        self.assertEqual(failed, [], "golden cases failed:\n" + "\n".join(failed))

    def test_every_kind_is_represented(self):
        kinds = {c["kind"] for c in self.data["cases"]}
        self.assertEqual(kinds, {"coverage", "deadlines", "payout"})

    def test_has_a_version(self):
        self.assertTrue(str(self.data.get("version", "")).strip(), "golden set needs a version")


class ScorerCatchesErrors(unittest.TestCase):
    """If the scorer passed everything, it would be worthless — check it fails on wrong answers."""

    def test_wrong_coverage_verdict_fails(self):
        case = {"id": "x", "kind": "coverage", "form": "tfpa-ho-2024-10",
                "facts": {"cause": "plumbing_leak", "sudden": True, "damaged": ["dwelling"]},
                "expect": {"verdict": "covered"}}  # wrong on purpose
        self.assertTrue(golden.score_coverage(case))

    def test_wrong_deadline_date_fails(self):
        case = {"id": "x", "kind": "deadlines", "state": "TX", "as_of": "2027-03-01",
                "events": {"notice_received": "2027-01-04"},
                "expect": [{"id": "tx.acknowledge", "due": "2099-01-01",
                            "act_by": "2099-01-01", "status": "met"}]}
        self.assertTrue(golden.score_deadlines(case))

    def test_wrong_payout_amount_fails(self):
        case = {"id": "x", "kind": "payout", "state": "TX",
                "policy": {"settlement": {"dwelling": "acv"}, "deductible": {"amount": 0}},
                "estimate": [{"coverage": "dwelling", "item": "x", "rcv": 1000}],
                "expect": {"net_now": "999.99"}}  # true value is 1000.00
        self.assertTrue(golden.score_payout(case))

    def test_wrong_deductible_fails(self):
        case = {"id": "x", "kind": "coverage", "form": "tfpa-ho-2024-10",
                "facts": {"cause": "hail", "sudden": True, "damaged": ["dwelling"]},
                "expect": {"verdict": "covered", "deductible": "all_other"}}  # hail takes wind_hail
        fails = golden.score_coverage(case)
        self.assertTrue(any("deductible" in f for f in fails))

    def test_unknown_deductible_key_is_a_clean_error(self):
        from golem.errors import DataError
        case = {"id": "x", "kind": "coverage", "form": "tfpa-ho-2024-10",
                "facts": {"cause": "hail", "sudden": True, "damaged": ["dwelling"]},
                "expect": {"verdict": "covered", "deductible": "nonsense"}}
        with self.assertRaises(DataError):
            golden.score_coverage(case)

    def test_prior_payments_reduce_net_now(self):
        case = {"id": "x", "kind": "payout", "prior_payments": 400,
                "policy": {"settlement": {"dwelling": "acv"}, "deductible": {"amount": 0}},
                "estimate": [{"coverage": "dwelling", "item": "x", "rcv": 1000}],
                "expect": {"net_now": "1000.00"}}  # wrong on purpose: 400 was already paid
        self.assertTrue(golden.score_payout(case))
        case["expect"] = {"net_now": "600.00"}
        self.assertEqual(golden.score_payout(case), [])

    def test_unknown_kind_is_rejected(self):
        from golem.errors import DataError
        with self.assertRaises(DataError):
            golden.run({"cases": [{"id": "x", "kind": "nonsense"}]})

    def test_missing_file_is_a_clean_error(self):
        from golem.errors import DataError
        with self.assertRaises(DataError):
            golden.load_golden(Path("does-not-exist.yaml"))


if __name__ == "__main__":
    unittest.main()
