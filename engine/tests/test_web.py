"""Tests for the workbench API (golem/web). No model is called: the facts are the ones typed into
the example claim files, so these run offline. Each test runs against a throwaway store, seeded
from the practice claims, so decisions don't leak between cases."""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from golem.reason.facts import Extraction, Fact
from golem.web import app as webapp
from golem.web.app import app

# The encryption-at-rest test needs the optional `cryptography` package.
needs_crypto = unittest.skipUnless(
    importlib.util.find_spec("cryptography") is not None,
    "cryptography is not installed; pip install '.[crypto]'",
)

RAIN = "TX-RAIN-TFPA-001"   # the handoff's covered example (wind made the opening)
ROOF = "TX-ROOF-TFPA-001"   # needs facts until documents are read


class WebApiTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._db = Path(self._tmp.name) / "golem.db"
        self._prev = os.environ.get("GOLEM_DATABASE_URL")
        self._prev_keys = os.environ.get("GOLEM_API_KEYS")
        os.environ["GOLEM_DATABASE_URL"] = f"sqlite:///{self._db.as_posix()}"
        os.environ.pop("GOLEM_API_KEYS", None)   # these cases run in open dev mode
        self._prev_extra = os.environ.get("GOLEM_SEED_EXTRA_CLAIMS")
        os.environ["GOLEM_SEED_EXTRA_CLAIMS"] = "0"   # seed only examples+india; keep the suite quick
        webapp.reset_store()           # drop any cached store from another test
        self.client = TestClient(app)

    def tearDown(self):
        webapp.reset_store()           # close the connection before the temp dir is removed
        if self._prev is None:
            os.environ.pop("GOLEM_DATABASE_URL", None)
        else:
            os.environ["GOLEM_DATABASE_URL"] = self._prev
        if self._prev_keys is not None:
            os.environ["GOLEM_API_KEYS"] = self._prev_keys
        if self._prev_extra is None:
            os.environ.pop("GOLEM_SEED_EXTRA_CLAIMS", None)
        else:
            os.environ["GOLEM_SEED_EXTRA_CLAIMS"] = self._prev_extra
        self._tmp.cleanup()

    # -- reads ---------------------------------------------------------------

    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

    def test_extra_claims_seed_when_enabled(self):
        """With GOLEM_SEED_EXTRA_CLAIMS on, the 92 practice + 44 grounded claims are seeded and
        tagged by collection so the picker can group them (default is on; the suite turns it off)."""
        os.environ["GOLEM_SEED_EXTRA_CLAIMS"] = "1"
        webapp.reset_store()
        claims = self.client.get("/api/claims").json()["claims"]
        by_collection: dict[str, int] = {}
        for c in claims:
            by_collection[c.get("collection") or "?"] = by_collection.get(c.get("collection") or "?", 0) + 1
        self.assertGreaterEqual(by_collection.get("practice", 0), 90)
        self.assertGreaterEqual(by_collection.get("grounded", 0), 40)
        self.assertIn("examples", by_collection)
        # A worked practice claim opens end to end (its facts are inline, no documents needed).
        a_practice = next(c for c in claims if c.get("collection") == "practice")
        self.assertEqual(self.client.get(f"/api/claim/{a_practice['id']}").status_code, 200)

    def test_concurrent_first_use_seeds_once(self):
        """The SPA fires several API calls at once on load. First-use init (open + seed the store)
        must happen exactly once: before the lock, concurrent requests double-created the tenant
        (UNIQUE violation) and wrote concurrently (database is locked)."""
        import threading
        webapp.reset_store()   # force a cold store, so every thread below hits first-use
        errors: list[str] = []

        def hit(path: str) -> None:
            try:
                r = self.client.get(path)
                if r.status_code != 200:
                    errors.append(f"{path}: {r.status_code} {r.text[:80]}")
            except Exception as e:  # noqa: BLE001 - the test records any failure
                errors.append(f"{path}: {e!r}")

        paths = ["/api/claims", "/api/queue", "/api/cases", "/api/health",
                 "/api/claims", "/api/queue", "/api/cases", "/api/claims"]
        threads = [threading.Thread(target=hit, args=(p,)) for p in paths]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [], f"concurrent first-use failed: {errors}")
        # The tenant was created once and the examples seeded, not duplicated.
        ids = {c["id"] for c in self.client.get("/api/claims").json()["claims"]}
        self.assertIn(RAIN, ids)

    def test_list_claims_includes_examples(self):
        r = self.client.get("/api/claims")
        self.assertEqual(r.status_code, 200)
        ids = {c["id"] for c in r.json()["claims"]}
        self.assertIn(RAIN, ids)
        rain = next(c for c in r.json()["claims"] if c["id"] == RAIN)
        self.assertEqual(rain["state"], "TX")
        self.assertEqual(rain["form"], "tfpa-ho-2024-10")

    def test_get_claim_worksheet(self):
        r = self.client.get(f"/api/claim/{RAIN}")
        self.assertEqual(r.status_code, 200)
        wf = r.json()
        self.assertEqual(wf["claim_id"], RAIN)
        self.assertEqual(wf["state"], "TX")
        self.assertIsNotNone(wf["coverage"])
        self.assertEqual(wf["coverage"]["verdict"], "covered")
        # Every step is shaped the way the UI expects.
        self.assertTrue(all({"question", "answer", "clause", "quote", "outcome"} <= set(s)
                            for s in wf["coverage"]["steps"]))
        self.assertEqual(wf["recommendation"]["decision"], "pay")
        self.assertIsInstance(wf["triage"], list)

    def test_get_claim_payout_is_strings(self):
        wf = self.client.get(f"/api/claim/{RAIN}").json()
        self.assertIsNotNone(wf["payout"])
        # Money crosses as strings so the cents are exact.
        self.assertIsInstance(wf["payout"]["net_now"], str)
        self.assertTrue(wf["payout"]["coverages"])

    def test_queue(self):
        r = self.client.get("/api/queue?as_of=2027-04-25")
        self.assertEqual(r.status_code, 200)
        q = r.json()
        self.assertEqual(q["total"], len(q["rows"]))
        self.assertTrue(q["total"] >= 1)
        self.assertIn("needs_attention", q)
        self.assertIn("covered", q["verdicts"])
        rain = next(row for row in q["rows"] if row["id"] == RAIN)
        self.assertEqual(rain["verdict"], "covered")
        self.assertEqual(rain["decision"], "pay")
        self.assertEqual(rain["net_now"], "1944.00")
        self.assertEqual(rain["deadlines"]["overdue"], 0)

    def test_unknown_claim_404(self):
        self.assertEqual(self.client.get("/api/claim/not-a-claim").status_code, 404)

    def test_bad_as_of_422(self):
        self.assertEqual(self.client.get(f"/api/claim/{RAIN}?as_of=nonsense").status_code, 422)

    def test_letters(self):
        r = self.client.get(f"/api/claim/{RAIN}/letters")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn("DRAFT", body["missing_documents"])
        self.assertIn("DRAFT", body["coverage"])

    # -- decisions and the audit trail --------------------------------------

    def test_approve_then_audit(self):
        r = self.client.post(f"/api/claim/{RAIN}/decision",
                             json={"decision": "pay", "actor": "maya", "reason": "agrees"})
        self.assertEqual(r.status_code, 200)
        entry = r.json()
        self.assertEqual(entry["action"], "approve")   # matches Golem's "pay"
        self.assertFalse(entry["is_correction"])

        a = self.client.get(f"/api/claim/{RAIN}/audit").json()
        self.assertEqual(len(a["entries"]), 1)
        self.assertTrue(a["chain_intact"])
        self.assertEqual(a["corrections"], 0)

    def test_edit_is_a_correction(self):
        self.client.post(f"/api/claim/{RAIN}/decision", json={"decision": "pay", "actor": "maya"})
        r = self.client.post(f"/api/claim/{RAIN}/decision",
                             json={"decision": "deny", "actor": "sam", "reason": "needs more proof"})
        self.assertEqual(r.json()["action"], "edit")
        self.assertTrue(r.json()["is_correction"])

        a = self.client.get("/api/audit").json()
        self.assertEqual(len(a["entries"]), 2)
        self.assertEqual(a["corrections"], 1)
        self.assertTrue(a["chain_intact"])

    def test_invalid_decision_422(self):
        r = self.client.post(f"/api/claim/{RAIN}/decision", json={"decision": "maybe"})
        self.assertEqual(r.status_code, 422)

    # -- request validation -------------------------------------------------

    def _post_decision(self, body):
        return self.client.post(f"/api/claim/{RAIN}/decision", json=body)

    def test_decision_rejects_a_malformed_amount(self):
        # A non-numeric amount used to reach Decimal() and 500; now it's a clean 422.
        r = self._post_decision({"decision": "pay_in_part", "amount": "lots"})
        self.assertEqual(r.status_code, 422)

    def test_decision_rejects_a_negative_amount(self):
        r = self._post_decision({"decision": "pay_in_part", "amount": "-100"})
        self.assertEqual(r.status_code, 422)

    def test_decision_rejects_an_unknown_provider(self):
        r = self._post_decision({"decision": "pay", "provider": "openai"})
        self.assertEqual(r.status_code, 422)

    def test_decision_rejects_an_overlong_actor(self):
        r = self._post_decision({"decision": "pay", "actor": "x" * 200})
        self.assertEqual(r.status_code, 422)

    def test_decision_rejects_unknown_fields(self):
        r = self._post_decision({"decision": "pay", "surprise": 1})
        self.assertEqual(r.status_code, 422)

    def test_decision_accepts_and_normalizes_a_valid_amount(self):
        r = self._post_decision({"decision": "pay_in_part", "amount": "1234.5", "actor": "maya"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["final"]["amount"], "1234.50")

    def test_unknown_provider_on_a_read_is_422(self):
        # Previously surfaced as a 503 (operator error); it's a caller error.
        r = self.client.get(f"/api/claim/{RAIN}", params={"provider": "openai"})
        self.assertEqual(r.status_code, 422)

    # -- read documents (upload -> facts -> walk) ---------------------------

    def _post_docs(self, claim_id, files, extraction):
        uploads = Path(self._tmp.name) / "uploads"
        with mock.patch("golem.reason.facts.extract", return_value=extraction), \
             mock.patch("golem.web.app.UPLOADS_DIR", uploads):
            return self.client.post(f"/api/claim/{claim_id}/read-documents", files=files)

    def test_read_documents_updates_coverage(self):
        # Reading the roof documents supplies the cause; roof wear is not sudden, so: not covered.
        ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "02-inspection.txt",
                                             "shingles about 24 years old")})
        files = [("files", ("01-fnol.txt", b"storm damaged the roof", "text/plain")),
                 ("files", ("02-inspection.txt", b"shingles about 24 years old", "text/plain"))]
        r = self._post_docs(ROOF, files, ex)
        self.assertEqual(r.status_code, 200)
        wf = r.json()
        self.assertIsNotNone(wf["facts"])
        self.assertTrue(any(f["name"] == "cause" for f in wf["facts"]["facts"]))
        self.assertEqual(wf["coverage"]["verdict"], "not_covered")
        self.assertEqual(wf["recommendation"]["decision"], "deny")

    def test_read_documents_accepts_a_pdf(self):
        from tests.test_documents import make_pdf
        ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "inspection.pdf",
                                             "shingles about 24 years old")})
        pdf = make_pdf("Inspector found shingles about 24 years old")
        files = [("files", ("inspection.pdf", pdf, "application/pdf"))]
        r = self._post_docs(ROOF, files, ex)
        self.assertEqual(r.status_code, 200)
        stored = webapp.tenant_store("practice").get_documents(ROOF)
        self.assertIn("shingles about 24 years old", stored["inspection.pdf"])

    def test_usage_is_tracked_and_exposed(self):
        # A read that calls the model records its token usage; /api/usage reports it per tenant.
        from golem import usage
        ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "02-inspection.txt",
                                             "shingles about 24 years old")})

        def fake_extract(documents, client=None, provider=None):
            usage.record("groq", "openai/gpt-oss-120b", 1000, 200)
            return ex

        files = [("files", ("02-inspection.txt", b"shingles about 24 years old", "text/plain"))]
        uploads = Path(self._tmp.name) / "uploads"
        with mock.patch("golem.reason.facts.extract", side_effect=fake_extract), \
             mock.patch("golem.web.app.UPLOADS_DIR", uploads):
            r = self.client.post(f"/api/claim/{ROOF}/read-documents", files=files)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["usage"]["calls"], 1)

        g = self.client.get("/api/usage")
        self.assertEqual(g.status_code, 200)
        body = g.json()
        self.assertEqual(body["summary"]["calls"], 1)
        self.assertEqual(body["summary"]["total_tokens"], 1200)
        self.assertEqual(body["entries"][0]["claim_id"], ROOF)
        self.assertEqual(body["entries"][0]["provider"], "groq")

    def test_erase_documents_deletes_content_and_audits_it(self):
        ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "note.txt",
                                             "shingles about 24 years old")})
        files = [("files", ("note.txt", b"shingles about 24 years old", "text/plain"))]
        uploads = Path(self._tmp.name) / "uploads"
        with mock.patch("golem.web.app.UPLOADS_DIR", uploads), \
             mock.patch("golem.reason.facts.extract", return_value=ex):
            self.client.post(f"/api/claim/{ROOF}/read-documents", files=files)
        t = webapp.tenant_store("practice")
        self.assertIn("note.txt", t.get_documents(ROOF))
        self.assertTrue((uploads / "practice" / ROOF / "note.txt").exists())

        with mock.patch("golem.web.app.UPLOADS_DIR", uploads):
            r = self.client.request("DELETE", f"/api/claim/{ROOF}/documents",
                                    params={"actor": "maya", "reason": "erasure request"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("note.txt", r.json()["removed"])      # erases every stored document for the claim
        self.assertEqual(t.get_documents(ROOF), {})                         # content gone
        self.assertFalse((uploads / "practice" / ROOF / "note.txt").exists())  # disk copy gone

        a = self.client.get(f"/api/claim/{ROOF}/audit").json()
        self.assertTrue(a["chain_intact"])
        erase = [e for e in a["entries"] if e["action"] == "erase_documents"]
        self.assertEqual(len(erase), 1)
        self.assertEqual(erase[0]["actor"], "maya")
        self.assertIn("note.txt", erase[0]["final"]["documents"])

    def test_audit_export_is_independently_verifiable(self):
        from golem import auditlog
        self.client.post(f"/api/claim/{RAIN}/decision", json={"decision": "pay", "actor": "maya"})
        r = self.client.get("/api/audit/export")
        self.assertEqual(r.status_code, 200)
        doc = r.json()
        self.assertEqual(doc["tenant"], "practice")
        self.assertTrue(doc["chain_intact"])
        self.assertEqual(doc["count"], 1)
        # The exported trail verifies on its own, with only the entries and the algorithm.
        self.assertEqual(auditlog.verify_entries(doc["entries"], doc["genesis"]), [])

    def test_erase_unknown_claim_is_404(self):
        r = self.client.request("DELETE", "/api/claim/NO-SUCH-CLAIM/documents")
        self.assertEqual(r.status_code, 404)

    @needs_crypto
    def test_uploaded_documents_are_encrypted_at_rest(self):
        from golem import crypto
        prev = os.environ.get("GOLEM_ENCRYPTION_KEY")
        os.environ["GOLEM_ENCRYPTION_KEY"] = crypto.new_key()
        try:
            ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "note.txt",
                                                 "shingles about 24 years old")})
            files = [("files", ("note.txt", b"shingles about 24 years old", "text/plain"))]
            self._post_docs(ROOF, files, ex)
            raw = webapp._open_store().conn.execute(
                "SELECT content FROM documents WHERE tenant_id='practice' AND claim_id=? AND name='note.txt'",
                (ROOF,)).fetchone()["content"]
            self.assertTrue(crypto.is_encrypted(raw))                 # on disk: ciphertext
            self.assertEqual(webapp.tenant_store("practice").get_documents(ROOF)["note.txt"],
                             "shingles about 24 years old")           # read: plaintext
        finally:
            if prev is None:
                os.environ.pop("GOLEM_ENCRYPTION_KEY", None)
            else:
                os.environ["GOLEM_ENCRYPTION_KEY"] = prev

    def test_read_documents_rejects_binary(self):
        files = [("files", ("scan.pdf", b"\xff\xfe\x00\x01binary", "application/pdf"))]
        r = self._post_docs(ROOF, files, Extraction())
        self.assertEqual(r.status_code, 422)

    def test_read_documents_needs_form(self):
        files = [("files", ("note.txt", b"some text", "text/plain"))]
        r = self._post_docs("TX-WATER-001", files, Extraction())
        self.assertEqual(r.status_code, 422)

    # -- the store is the system of record ----------------------------------

    def test_decisions_persist_in_the_store(self):
        self.client.post(f"/api/claim/{RAIN}/decision", json={"decision": "pay", "actor": "maya"})
        t = webapp.tenant_store("practice")
        rows = t.decisions(RAIN)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].actor, "maya")
        self.assertEqual(t.verify(), [])            # the stored chain is intact

    def test_uploaded_documents_land_in_the_store(self):
        ex = Extraction(facts={"cause": Fact("cause", "roof_wear", "02-inspection.txt",
                                             "shingles about 24 years old")})
        files = [("files", ("note.txt", b"storm damaged the roof", "text/plain"))]
        self._post_docs(ROOF, files, ex)
        self.assertEqual(webapp.tenant_store("practice").get_documents(ROOF)["note.txt"], "storm damaged the roof")


class SpaServingTest(unittest.TestCase):
    """The deploy mode where one process serves the API and the built frontend."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dist = Path(self._tmp.name) / "dist"
        (self.dist / "assets").mkdir(parents=True)
        (self.dist / "index.html").write_text(
            "<!doctype html><title>Golem</title><div id=\"root\"></div>", encoding="utf-8")
        (self.dist / "assets" / "app.js").write_text("console.log('golem')", encoding="utf-8")
        self._prev_dist = os.environ.get("GOLEM_WEB_DIST")
        self._prev_keys = os.environ.get("GOLEM_API_KEYS")
        os.environ["GOLEM_WEB_DIST"] = str(self.dist)
        os.environ.pop("GOLEM_API_KEYS", None)
        self.client = TestClient(app)

    def tearDown(self):
        if self._prev_dist is None:
            os.environ.pop("GOLEM_WEB_DIST", None)
        else:
            os.environ["GOLEM_WEB_DIST"] = self._prev_dist
        if self._prev_keys is not None:
            os.environ["GOLEM_API_KEYS"] = self._prev_keys
        self._tmp.cleanup()

    def test_root_serves_the_spa_index(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/html", r.headers["content-type"])
        self.assertIn('<div id="root">', r.text)

    def test_a_real_asset_is_served_with_its_type(self):
        r = self.client.get("/assets/app.js")
        self.assertEqual(r.status_code, 200)
        self.assertIn("golem", r.text)
        self.assertIn("javascript", r.headers["content-type"])

    def test_unknown_path_falls_back_to_index(self):
        r = self.client.get("/anything/not/a/file")
        self.assertEqual(r.status_code, 200)
        self.assertIn('<div id="root">', r.text)

    def test_api_routes_win_over_the_spa(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])

    def test_unknown_api_path_is_404_not_the_spa(self):
        r = self.client.get("/api/does-not-exist")
        self.assertEqual(r.status_code, 404)

    def test_a_traversal_path_cannot_escape_the_build(self):
        r = self.client.get("/../../etc/passwd")
        # Normalised and served as the SPA entry, never a file outside the build.
        self.assertEqual(r.status_code, 200)
        self.assertIn('<div id="root">', r.text)

    def test_no_build_present_is_a_clear_404(self):
        os.environ["GOLEM_WEB_DIST"] = str(Path(self._tmp.name) / "no-build-here")
        r = self.client.get("/")
        self.assertEqual(r.status_code, 404)
        self.assertIn("No built frontend", r.json()["detail"])


if __name__ == "__main__":
    unittest.main()


class ChosenClaimsAndDollars(WebApiTest):
    def test_queue_works_only_the_chosen_claims(self):
        q = self.client.get("/api/queue", params={"ids": "IN-FLOOD-101,TX-RAIN-TFPA-001"}).json()
        self.assertEqual(sorted(r["id"] for r in q["rows"]), ["IN-FLOOD-101", "TX-RAIN-TFPA-001"])
        self.assertTrue(all(r["currency"] == "USD" for r in q["rows"]))

    def test_indian_claims_are_listed_with_their_peril(self):
        claims = self.client.get("/api/claims").json()["claims"]
        india = [c for c in claims if c["state"] == "IN"]
        self.assertGreaterEqual(len(india), 30)
        self.assertTrue(all(c["peril"] for c in india))

    def test_a_typed_dollar_amount_is_recorded_in_rupees(self):
        wf = self.client.get("/api/claim/IN-FLOOD-107").json()
        shown = wf["recommendation"]["amount"]
        # Typing the amount shown approves it, recorded at the exact rupee figure.
        d = self.client.post("/api/claim/IN-FLOOD-107/decision",
                             json={"decision": "pay", "amount": shown, "actor": "t"}).json()
        self.assertEqual(d["action"], "approve")
        self.assertEqual(d["final"]["amount"], "160000.00")
        # A different dollar amount is converted at the rate: $1,000 -> Rs 92,140.
        d = self.client.post("/api/claim/IN-FLOOD-107/decision",
                             json={"decision": "pay", "amount": "1000", "actor": "t"}).json()
        self.assertEqual(d["final"]["amount"], "92140.00")


class ClaimCards(WebApiTest):
    def test_queue_rows_carry_a_title_and_kind(self):
        q = self.client.get("/api/queue", params={"ids": RAIN}).json()
        self.assertEqual(q["rows"][0]["title"], "Wind-driven rain")
        self.assertEqual(q["rows"][0]["kind"], "TX · Homeowners")

    def test_worksheet_quotes_the_notice_verbatim(self):
        card = self.client.get(f"/api/claim/{RAIN}").json()["card"]
        self.assertEqual(card["form_name"], "TFPA Homeowners")
        self.assertEqual(card["notice"]["source"], "01-fnol.txt")
        fnol = (webapp.CLAIMS_DIR / "tx-rain-tfpa-001" / "01-fnol.txt").read_text(encoding="utf-8")
        self.assertIn(card["notice"]["text"].split(" then ")[0], " ".join(fnol.split()))
