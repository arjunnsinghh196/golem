"""The standalone audit-chain algorithm: a good chain verifies, and each kind of tampering is caught,
working on plain dicts with no store."""

import unittest

from golem import auditlog


def chain(*bodies: dict) -> list[dict]:
    """Build a valid chain from partial entry bodies (seq/prev_hash/entry_hash filled in)."""
    entries: list[dict] = []
    prev = auditlog.GENESIS
    for i, body in enumerate(bodies, start=1):
        e = {"seq": i, "at": f"2027-01-0{i}T00:00:00Z", "claim_id": "C1", "actor": "maya",
             "action": "approve", "recommended": {}, "final": {}, "is_correction": False,
             "reason": "", "prev_hash": prev, **body}
        e["entry_hash"] = auditlog.entry_hash(e)
        entries.append(e)
        prev = e["entry_hash"]
    return entries


class AuditLog(unittest.TestCase):
    def test_good_chain_verifies(self):
        self.assertEqual(auditlog.verify_entries(chain({}, {}, {})), [])

    def test_empty_chain_verifies(self):
        self.assertEqual(auditlog.verify_entries([]), [])

    def test_altered_content_is_caught(self):
        entries = chain({}, {})
        entries[0]["final"] = {"decision": "deny"}     # change a field without re-hashing
        problems = auditlog.verify_entries(entries)
        self.assertTrue(any("seq 1" in p and "entry_hash" in p for p in problems))

    def test_broken_link_is_caught(self):
        entries = chain({}, {})
        entries[1]["prev_hash"] = "0" * 64             # no longer points at entry 1
        problems = auditlog.verify_entries(entries)
        self.assertTrue(any("seq 2" in p and "prev_hash" in p for p in problems))

    def test_out_of_order_is_caught(self):
        entries = chain({}, {})
        entries.reverse()
        self.assertTrue(auditlog.verify_entries(entries))

    def test_missing_field_is_reported_not_crashed(self):
        entries = chain({})
        del entries[0]["reason"]
        problems = auditlog.verify_entries(entries)
        self.assertTrue(any("missing field" in p for p in problems))

    def test_entry_hash_ignores_unhashed_extras(self):
        e = {"seq": 1, "at": "t", "claim_id": "C", "actor": "a", "action": "approve",
             "recommended": {}, "final": {}, "is_correction": False, "reason": "", "prev_hash": auditlog.GENESIS}
        h1 = auditlog.entry_hash(e)
        h2 = auditlog.entry_hash({**e, "entry_hash": "whatever", "extra": 1})   # extras not signed
        self.assertEqual(h1, h2)


if __name__ == "__main__":
    unittest.main()
