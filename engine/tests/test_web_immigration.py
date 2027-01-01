"""Tests for the Immigration Desk (N-400) endpoints of the workbench API (golem/web). The cases are
source-grounded YAML read from disk and walked offline (no model, no store), so these run anywhere.
Quotes attach only when the rulebook sources are fetched locally; the cites are always present."""

import os
import unittest

from fastapi.testclient import TestClient

from golem.web import app as webapp
from golem.web.app import app

CLEAR = "nat-5yr-clear"      # meets every test
GMC = "nat-5yr-gmc-trap"     # a good-moral-character referral


class ImmigrationApiTest(unittest.TestCase):
    def setUp(self):
        self._prev_keys = os.environ.get("GOLEM_API_KEYS")
        os.environ.pop("GOLEM_API_KEYS", None)   # open dev mode
        webapp.reset_store()
        self.client = TestClient(app)

    def tearDown(self):
        webapp.reset_store()
        if self._prev_keys is not None:
            os.environ["GOLEM_API_KEYS"] = self._prev_keys

    def test_lists_cases_with_verdicts(self):
        r = self.client.get("/api/cases")
        self.assertEqual(r.status_code, 200)
        cases = r.json()["cases"]
        self.assertGreaterEqual(len(cases), 7)   # the seven hand-computed practice cases
        ids = {c["id"] for c in cases}
        self.assertIn(CLEAR, ids)
        for c in cases:
            self.assertIn("verdict", c)
            self.assertIn("verdict_label", c)
            self.assertIn("basis_label", c)
            self.assertIsInstance(c["needs_attention"], bool)

    def test_clear_case_meets_tests(self):
        r = self.client.get(f"/api/case/{CLEAR}")
        self.assertEqual(r.status_code, 200)
        e = r.json()
        self.assertEqual(e["verdict"], "meets_tests")
        self.assertFalse(e["needs_attention"] if "needs_attention" in e else False)
        # Every gate carries a cite; the physical-presence count is present and passes.
        self.assertTrue(e["gates"])
        for g in e["gates"]:
            self.assertTrue(g["cites"] or g["quote_cite"], f"gate {g['id']} has no citation")
        self.assertIsNotNone(e["presence"])
        self.assertGreaterEqual(e["presence"]["present_days"], e["presence"]["required_days"])
        self.assertTrue(e["disclaimer"])   # the UPL guardrail is always shown

    def test_gmc_case_refers_to_a_human(self):
        r = self.client.get(f"/api/case/{GMC}")
        self.assertEqual(r.status_code, 200)
        e = r.json()
        # A discretionary good-moral-character call escalates to the signing representative.
        self.assertTrue(e["escalation"]["escalate"] or e["escalation"]["review"])
        moral = any("moral" in t["code"] or "moral" in t["detail"].lower()
                    for t in e["escalation"]["triggers"])
        self.assertTrue(moral)

    def test_unknown_case_is_404(self):
        self.assertEqual(self.client.get("/api/case/does-not-exist").status_code, 404)

    def test_case_id_cannot_escape_the_folder(self):
        # A traversal path must not read a file outside the cases folder.
        r = self.client.get("/api/case/..%2f..%2fclaims%2fexamples%2ftx-rain-tfpa-001")
        self.assertEqual(r.status_code, 404)


if __name__ == "__main__":
    unittest.main()
