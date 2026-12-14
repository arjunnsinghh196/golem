"""Audit-log tests: the append-only hash chain, approvals vs corrections, tamper detection, and the
recommendation pulled from a worked file."""

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from golem.audit import (GENESIS, corrections, load_log, record, recommendation, verify)
from golem.workfile import work_file

REC_PAY = {"decision": "pay", "amount": "1944.00", "clauses": ["I.perils.3"]}
T0 = datetime(2026, 12, 14, 9, 0, 0, tzinfo=timezone.utc)

COVERED = """\
id: WF-COVERED
state: TX
summary: Wind opened the roof and rain came in.
documents_dir: docs
facts: {cause: rain, wind_opening: true, sudden: true, damaged: [dwelling, personal_property], vacant_days: 0, intentional: false, mold: false}
policy:
  form: tfpa-ho-2024-10
  limits: {dwelling: 180000, personal_property: 40000}
  settlement: {dwelling: acv, personal_property: acv}
  deductible: {amount: 1800}
estimate:
  - {coverage: dwelling, item: Roof, rcv: 3200, depreciation: 500}
events: {notice_received: 2027-04-19}
"""


class Recording(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.log = Path(self._d.name) / "sub" / "decisions.jsonl"   # parent is created on first write

    def tearDown(self):
        self._d.cleanup()

    def test_approval(self):
        e = record(self.log, "C1", "maya", "pay", REC_PAY, now=T0)
        self.assertEqual(e.action, "approve")
        self.assertFalse(e.is_correction)
        self.assertEqual(e.seq, 1)
        self.assertEqual(e.prev_hash, GENESIS)

    def test_edit_is_a_correction(self):
        e = record(self.log, "C1", "sr", "deny", REC_PAY, reason="wind opening unproven", now=T0)
        self.assertEqual(e.action, "edit")
        self.assertTrue(e.is_correction)

    def test_amount_change_alone_is_a_correction(self):
        e = record(self.log, "C1", "sr", "pay", REC_PAY, amount=1500, now=T0)
        self.assertTrue(e.is_correction)
        self.assertEqual(e.final["amount"], "1500.00")

    def test_chain_links_each_entry_to_the_last(self):
        record(self.log, "C1", "a", "pay", REC_PAY, now=T0)
        e2 = record(self.log, "C2", "b", "deny", REC_PAY, now=T0)
        self.assertEqual(e2.seq, 2)
        self.assertNotEqual(e2.prev_hash, GENESIS)
        self.assertEqual(verify(self.log), [])

    def test_invalid_decision_raises(self):
        with self.assertRaises(ValueError):
            record(self.log, "C1", "a", "maybe", REC_PAY)

    def test_corrections_filters(self):
        record(self.log, "C1", "a", "pay", REC_PAY, now=T0)             # approval
        record(self.log, "C2", "b", "deny", REC_PAY, reason="x", now=T0)  # correction
        self.assertEqual(len(load_log(self.log)), 2)
        self.assertEqual(len(corrections(self.log)), 1)
        self.assertEqual(corrections(self.log)[0]["claim_id"], "C2")


class Tamper(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.log = Path(self._d.name) / "decisions.jsonl"
        record(self.log, "C1", "a", "pay", REC_PAY, now=T0)
        record(self.log, "C2", "b", "deny", REC_PAY, reason="orig", now=T0)

    def tearDown(self):
        self._d.cleanup()

    def test_good_log_verifies(self):
        self.assertEqual(verify(self.log), [])

    def test_altering_a_past_line_breaks_the_chain(self):
        lines = self.log.read_text(encoding="utf-8").splitlines()
        lines[0] = lines[0].replace('"pay"', '"deny"')      # rewrite history
        self.log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        problems = verify(self.log)
        self.assertTrue(problems)
        self.assertTrue(any("altered" in p for p in problems))

    def test_removing_the_first_line_is_caught(self):
        lines = self.log.read_text(encoding="utf-8").splitlines()
        self.log.write_text(lines[1] + "\n", encoding="utf-8")  # drop entry #1, leaving #2 at position 1
        self.assertTrue(verify(self.log))                       # seq 2 at position 1, prev_hash != GENESIS


class Recommendation(unittest.TestCase):
    def test_from_a_covered_worked_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.yaml"
            p.write_text(COVERED, encoding="utf-8")
            wf = work_file(p)
            rec = recommendation(wf)
            self.assertEqual(rec["decision"], "pay")
            self.assertIsNotNone(rec["amount"])
            self.assertIn("I.perils.3", rec["clauses"])


if __name__ == "__main__":
    unittest.main()
