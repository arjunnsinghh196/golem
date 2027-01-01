"""Workbench API auth and per-tenant scoping.

Two modes: open dev mode (no keys configured) and authenticated mode (GOLEM_API_KEYS set). In
authenticated mode a request must carry its key, and the data store's tenant isolation must hold
across the API — one firm's decisions never show up for another.
"""

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from golem.web import app as webapp
from golem.web.app import app

RAIN = "TX-RAIN-TFPA-001"


class AuthModeTest(unittest.TestCase):
    """GOLEM_API_KEYS set: every data endpoint needs a valid key."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        db = Path(self._tmp.name) / "golem.db"
        self._saved = {k: os.environ.get(k)
                       for k in ("GOLEM_DATABASE_URL", "GOLEM_API_KEYS", "GOLEM_SEED_EXTRA_CLAIMS")}
        os.environ["GOLEM_DATABASE_URL"] = f"sqlite:///{db.as_posix()}"
        os.environ["GOLEM_API_KEYS"] = "k-alpha:alpha, k-beta:beta"
        os.environ["GOLEM_SEED_EXTRA_CLAIMS"] = "0"   # two tenants × lean seed keeps this quick
        webapp.reset_store()
        self.client = TestClient(app)

    def tearDown(self):
        webapp.reset_store()
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmp.cleanup()

    def test_health_is_public_and_reports_auth_on(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["auth"], "enabled")

    def test_no_key_is_401(self):
        self.assertEqual(self.client.get("/api/claims").status_code, 401)

    def test_bad_key_is_401(self):
        r = self.client.get("/api/claims", headers={"Authorization": "Bearer nope"})
        self.assertEqual(r.status_code, 401)

    def test_good_bearer_key_works(self):
        r = self.client.get("/api/claims", headers={"Authorization": "Bearer k-alpha"})
        self.assertEqual(r.status_code, 200)
        self.assertIn(RAIN, {c["id"] for c in r.json()["claims"]})

    def test_x_api_key_header_works(self):
        r = self.client.get("/api/claims", headers={"X-API-Key": "k-beta"})
        self.assertEqual(r.status_code, 200)

    def test_decisions_are_isolated_by_tenant(self):
        alpha = {"Authorization": "Bearer k-alpha"}
        beta = {"Authorization": "Bearer k-beta"}
        # Alpha records a decision on the shared practice claim.
        rec = self.client.post(f"/api/claim/{RAIN}/decision", json={"decision": "pay", "actor": "a"},
                               headers=alpha)
        self.assertEqual(rec.status_code, 200)
        # Alpha sees it; beta sees an empty, intact trail.
        self.assertEqual(len(self.client.get("/api/audit", headers=alpha).json()["entries"]), 1)
        beta_audit = self.client.get("/api/audit", headers=beta).json()
        self.assertEqual(beta_audit["entries"], [])
        self.assertTrue(beta_audit["chain_intact"])


class DevModeTest(unittest.TestCase):
    """No GOLEM_API_KEYS: the API is open and serves the single configured tenant."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        db = Path(self._tmp.name) / "golem.db"
        self._saved = {k: os.environ.get(k) for k in ("GOLEM_DATABASE_URL", "GOLEM_API_KEYS")}
        os.environ["GOLEM_DATABASE_URL"] = f"sqlite:///{db.as_posix()}"
        os.environ.pop("GOLEM_API_KEYS", None)
        webapp.reset_store()
        self.client = TestClient(app)

    def tearDown(self):
        webapp.reset_store()
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self._tmp.cleanup()

    def test_open_without_a_key(self):
        self.assertEqual(self.client.get("/api/claims").status_code, 200)

    def test_health_reports_auth_off(self):
        self.assertEqual(self.client.get("/api/health").json()["auth"], "disabled")


if __name__ == "__main__":
    unittest.main()
