"""The data store: tenants, claims, documents, the decision chain, tenant isolation, and seeding."""

import importlib.util
import os
import unittest
from decimal import Decimal

from golem import auditlog, crypto
from golem.errors import StoreError
from golem.store import Store, connect
from golem.store.seed import seed_examples

# Encryption at rest needs the optional `cryptography` package.
needs_crypto = unittest.skipUnless(
    importlib.util.find_spec("cryptography") is not None,
    "cryptography is not installed; pip install '.[crypto]'",
)


def fresh() -> Store:
    return Store.open("sqlite:///:memory:")


class Connect(unittest.TestCase):
    def test_memory_and_bare_path_and_unsupported(self):
        connect("sqlite:///:memory:").close()
        connect(":memory:").close()
        with self.assertRaises(StoreError):
            connect("postgres://localhost/db")

    def test_schema_is_idempotent(self):
        s = fresh()
        s.init_schema()   # second time is a no-op, not an error
        s.close()


class Tenants(unittest.TestCase):
    def test_create_get_list(self):
        s = fresh()
        t = s.create_tenant("acme", "Acme Adjusting")
        self.assertEqual(t.id, "acme")
        self.assertIsNotNone(s.get_tenant("acme"))
        self.assertEqual([x.id for x in s.tenants()], ["acme"])
        s.close()

    def test_duplicate_tenant_raises(self):
        s = fresh()
        s.create_tenant("acme", "Acme")
        with self.assertRaises(StoreError):
            s.create_tenant("acme", "Acme again")
        s.close()

    def test_tenant_view_requires_existing_tenant(self):
        s = fresh()
        with self.assertRaises(StoreError):
            s.tenant("ghost")
        s.close()


class Claims(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()

    def test_put_get_roundtrip_including_json(self):
        self.t.put_claim("C-1", state="TX", line="homeowners", peril="wind",
                         summary="roof", documents_dir="c-1",
                         data={"facts": {"cause": "rain"}, "policy": {"form": "f1"}})
        got = self.t.get_claim("C-1")
        self.assertIsNotNone(got)
        self.assertEqual(got.state, "TX")
        self.assertEqual(got.data["facts"]["cause"], "rain")
        self.assertEqual(got.documents_dir, "c-1")

    def test_upsert_replaces_not_duplicates(self):
        self.t.put_claim("C-1", summary="first")
        self.t.put_claim("C-1", summary="second")
        self.assertEqual(len(self.t.list_claims()), 1)
        self.assertEqual(self.t.get_claim("C-1").summary, "second")

    def test_missing_claim_is_none(self):
        self.assertIsNone(self.t.get_claim("nope"))

    def test_documents_roundtrip(self):
        self.t.put_claim("C-1")
        self.t.put_documents("C-1", {"01.txt": "hello", "02.txt": "world"})
        self.assertEqual(self.t.get_documents("C-1"), {"01.txt": "hello", "02.txt": "world"})


class TenantIsolation(unittest.TestCase):
    def test_one_tenant_cannot_see_anothers_rows(self):
        s = fresh()
        s.create_tenant("a", "A")
        s.create_tenant("b", "B")
        ta, tb = s.tenant("a"), s.tenant("b")
        ta.put_claim("SHARED-ID", summary="A's claim")
        ta.put_documents("SHARED-ID", {"doc.txt": "a-only"})
        ta.record_decision("SHARED-ID", actor="maya", action="approve",
                           recommended={"decision": "pay"}, final={"decision": "pay"},
                           is_correction=False)
        # Same claim id, different tenant: B sees nothing of A's.
        self.assertIsNone(tb.get_claim("SHARED-ID"))
        self.assertEqual(tb.list_claims(), [])
        self.assertEqual(tb.get_documents("SHARED-ID"), {})
        self.assertEqual(tb.decisions(), [])
        # A still has its own.
        self.assertEqual(ta.get_claim("SHARED-ID").summary, "A's claim")
        self.assertEqual(len(ta.decisions()), 1)
        s.close()

    def test_each_tenant_has_its_own_decision_sequence(self):
        s = fresh()
        s.create_tenant("a", "A")
        s.create_tenant("b", "B")
        ta, tb = s.tenant("a"), s.tenant("b")
        for _ in range(3):
            ta.record_decision("C", actor="x", action="approve",
                               recommended={}, final={}, is_correction=False)
        d = tb.record_decision("C", actor="y", action="approve",
                               recommended={}, final={}, is_correction=False)
        self.assertEqual(d.seq, 1)                 # B's first, not 4
        self.assertEqual([x.seq for x in ta.decisions()], [1, 2, 3])
        self.assertEqual(ta.verify(), [])
        self.assertEqual(tb.verify(), [])
        s.close()


class DecisionChain(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()

    def test_chain_links_and_verifies(self):
        d1 = self.t.record_decision("C-1", actor="maya", action="approve",
                                    recommended={"decision": "pay"}, final={"decision": "pay"},
                                    is_correction=False)
        d2 = self.t.record_decision("C-1", actor="sam", action="edit",
                                    recommended={"decision": "pay"}, final={"decision": "deny"},
                                    is_correction=True, reason="late notice")
        self.assertEqual(d1.seq, 1)
        self.assertEqual(d2.prev_hash, d1.entry_hash)
        self.assertEqual(self.t.verify(), [])
        self.assertEqual(len(self.t.corrections()), 1)
        self.assertEqual(self.t.decisions("C-1"), [d1, d2])

    def test_tampering_breaks_the_chain(self):
        self.t.record_decision("C-1", actor="maya", action="approve",
                               recommended={"decision": "pay"}, final={"decision": "pay"},
                               is_correction=False)
        self.t.record_decision("C-1", actor="sam", action="approve",
                               recommended={"decision": "pay"}, final={"decision": "pay"},
                               is_correction=False)
        # Edit a past row directly, as an attacker would, without fixing the hashes.
        self.t.conn.execute(
            "UPDATE decisions SET final = ? WHERE tenant_id = ? AND seq = 1",
            ('{"decision": "deny"}', "acme"))
        self.t.conn.commit()
        problems = self.t.verify()
        self.assertTrue(problems)
        self.assertTrue(any("seq 1" in p or "decision 1" in p for p in problems))


class Seeding(unittest.TestCase):
    def test_seeds_the_example_claims_idempotently(self):
        s = fresh()
        first = seed_examples(s)
        self.assertGreaterEqual(first["claims"], 5)      # the five practice claims, at least
        self.assertGreater(first["documents"], 0)
        t = s.tenant(first["tenant"])
        self.assertEqual(len(t.list_claims()), first["claims"])
        # A claim keeps its rich shape.
        roof = next((c for c in t.list_claims() if "ROOF" in c.claim_id.upper()), None)
        self.assertIsNotNone(roof)
        self.assertIn("policy", roof.data)
        # Re-seeding replaces, doesn't duplicate.
        second = seed_examples(s)
        self.assertEqual(second["claims"], first["claims"])
        self.assertEqual(len(t.list_claims()), first["claims"])
        s.close()


class UsageLedger(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()

    def _record(self, prompt, completion, cost, *, claim_id="C1", priced=True):
        return self.t.record_usage(provider="groq", model="openai/gpt-oss-120b", operation="extract",
                                   prompt_tokens=prompt, completion_tokens=completion,
                                   total_tokens=prompt + completion, cost_usd=Decimal(cost),
                                   priced=priced, claim_id=claim_id)

    def test_round_trip_keeps_the_decimal_cost(self):
        u = self._record(1000, 200, "0.000270")
        self.assertEqual(u.seq, 1)
        back = self.t.usage()[0]
        self.assertEqual(back.cost_usd, Decimal("0.000270"))
        self.assertEqual((back.prompt_tokens, back.total_tokens, back.priced), (1000, 1200, True))

    def test_summary_totals_and_filter_by_claim(self):
        self._record(1000, 200, "0.000270", claim_id="C1")
        self._record(500, 100, "0.000135", claim_id="C2")
        summary = self.t.usage_summary()
        self.assertEqual(summary["calls"], 2)
        self.assertEqual(summary["total_tokens"], 1800)
        self.assertEqual(summary["estimated_cost_usd"], "0.000405")
        self.assertTrue(summary["priced"])
        self.assertEqual(len(self.t.usage("C1")), 1)

    def test_unpriced_call_marks_the_summary(self):
        self._record(1000, 200, "0", priced=False)
        self.assertFalse(self.t.usage_summary()["priced"])

    def test_usage_is_isolated_by_tenant(self):
        self.s.create_tenant("other", "Other")
        other = self.s.tenant("other")
        self._record(1000, 200, "0.000270")
        self.assertEqual(other.usage(), [])
        d = other.record_usage(provider="groq", model="m", operation="extract", prompt_tokens=1,
                               completion_tokens=1, total_tokens=2, cost_usd=Decimal("0"),
                               priced=False)
        self.assertEqual(d.seq, 1)   # its own sequence, not continuing acme's


class DocumentDeletion(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()

    def _age(self, claim_id, name, iso):
        self.t.conn.execute(
            "UPDATE documents SET created_at = ? WHERE tenant_id = ? AND claim_id = ? AND name = ?",
            (iso, "acme", claim_id, name))
        self.t.conn.commit()

    def test_delete_documents_removes_content_but_not_the_audit_trail(self):
        self.t.put_documents("C1", {"a.txt": "x", "b.txt": "y"})
        self.t.record_decision("C1", actor="maya", action="approve",
                               recommended={}, final={}, is_correction=False)
        removed = self.t.delete_documents("C1")
        self.assertEqual(removed, ["a.txt", "b.txt"])
        self.assertEqual(self.t.get_documents("C1"), {})
        self.assertEqual(len(self.t.decisions("C1")), 1)   # the decision survives the deletion
        self.assertEqual(self.t.verify(), [])

    def test_purge_before_cutoff_leaves_newer_documents(self):
        self.t.put_documents("C1", {"old.txt": "x"})
        self.t.put_documents("C2", {"new.txt": "y"})
        self._age("C1", "old.txt", "2020-01-01T00:00:00Z")
        purged = self.t.purge_documents_before("2021-01-01T00:00:00Z")
        self.assertEqual(purged, {"C1": ["old.txt"]})
        self.assertEqual(self.t.get_documents("C1"), {})
        self.assertEqual(self.t.get_documents("C2"), {"new.txt": "y"})

    def test_record_event_extends_the_chain_and_verifies(self):
        self.t.record_decision("C1", actor="maya", action="approve",
                               recommended={"decision": "pay"}, final={"decision": "pay"},
                               is_correction=False)
        ev = self.t.record_event("C1", actor="retention", action="purge_documents",
                                 detail={"documents": ["a.txt"]}, reason="retention")
        self.assertEqual((ev.seq, ev.action, ev.is_correction), (2, "purge_documents", False))
        self.assertEqual([d.action for d in self.t.decisions()], ["approve", "purge_documents"])
        self.assertEqual(self.t.verify(), [])               # the chain spans decisions and events
        self.assertEqual(len(self.t.corrections()), 0)      # an event is not a correction


class AuditExport(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()

    def _two(self):
        self.t.record_decision("C1", actor="maya", action="approve",
                               recommended={"decision": "pay"}, final={"decision": "pay"},
                               is_correction=False)
        self.t.record_decision("C1", actor="sam", action="edit",
                               recommended={"decision": "pay"}, final={"decision": "deny"},
                               is_correction=True, reason="late notice")

    def test_export_is_a_self_verifying_document(self):
        self._two()
        doc = self.t.export_audit()
        self.assertEqual((doc["tenant"], doc["count"], doc["chain_intact"]), ("acme", 2, True))
        self.assertEqual(doc["genesis"], "0" * 64)
        # The exported entries verify on their own, with no access to the store.
        self.assertEqual(auditlog.verify_entries(doc["entries"], doc["genesis"]), [])

    def test_export_reports_a_broken_chain(self):
        self._two()
        self.s.conn.execute("UPDATE decisions SET final = ? WHERE tenant_id = ? AND seq = 1",
                            ('{"decision": "deny"}', "acme"))
        self.s.conn.commit()
        doc = self.t.export_audit()
        self.assertFalse(doc["chain_intact"])
        self.assertTrue(doc["problems"])
        self.assertTrue(auditlog.verify_entries(doc["entries"]))   # the export shows it too

    def test_verify_all_finds_the_broken_tenant(self):
        self.s.create_tenant("other", "Other")
        self._two()
        self.s.tenant("other").record_decision("X", actor="a", action="approve",
                                               recommended={}, final={}, is_correction=False)
        self.assertEqual(self.s.verify_all(), {})               # all intact
        self.s.conn.execute("UPDATE decisions SET actor = 'mallory' WHERE tenant_id='acme' AND seq=1")
        self.s.conn.commit()
        broken = self.s.verify_all()
        self.assertEqual(list(broken), ["acme"])                # only the tampered tenant


@needs_crypto
class EncryptionAtRest(unittest.TestCase):
    def setUp(self):
        self._prev = os.environ.get("GOLEM_ENCRYPTION_KEY")
        os.environ["GOLEM_ENCRYPTION_KEY"] = crypto.new_key()
        self.s = fresh()
        self.s.create_tenant("acme", "Acme")
        self.t = self.s.tenant("acme")

    def tearDown(self):
        self.s.close()
        if self._prev is None:
            os.environ.pop("GOLEM_ENCRYPTION_KEY", None)
        else:
            os.environ["GOLEM_ENCRYPTION_KEY"] = self._prev

    def _raw(self, claim_id, name):
        return self.s.conn.execute(
            "SELECT content FROM documents WHERE tenant_id='acme' AND claim_id=? AND name=?",
            (claim_id, name)).fetchone()["content"]

    def test_content_is_ciphertext_at_rest_but_reads_back_plaintext(self):
        self.t.put_document("C1", "fnol.txt", "supply line burst under the sink")
        raw = self._raw("C1", "fnol.txt")
        self.assertTrue(crypto.is_encrypted(raw))          # on disk: ciphertext
        self.assertNotIn("supply line", raw)
        self.assertEqual(self.t.get_documents("C1"),
                         {"fnol.txt": "supply line burst under the sink"})   # read: plaintext

    def test_byte_size_is_the_plaintext_size(self):
        self.t.put_document("C1", "a.txt", "hello")
        row = self.s.conn.execute(
            "SELECT byte_size FROM documents WHERE tenant_id='acme' AND claim_id='C1' AND name='a.txt'"
        ).fetchone()
        self.assertEqual(row["byte_size"], 5)

    def test_reencrypt_encrypts_existing_plaintext_rows(self):
        # Write a plaintext row with encryption off, then turn it on and migrate.
        os.environ.pop("GOLEM_ENCRYPTION_KEY", None)
        self.t.put_document("C1", "old.txt", "written before encryption")
        self.assertFalse(crypto.is_encrypted(self._raw("C1", "old.txt")))
        os.environ["GOLEM_ENCRYPTION_KEY"] = crypto.new_key()
        changed = self.s.reencrypt_documents()
        self.assertEqual(changed, 1)
        self.assertTrue(crypto.is_encrypted(self._raw("C1", "old.txt")))
        self.assertEqual(self.t.get_documents("C1"), {"old.txt": "written before encryption"})
        self.assertEqual(self.s.reencrypt_documents(), 0)   # idempotent: already encrypted


if __name__ == "__main__":
    unittest.main()
