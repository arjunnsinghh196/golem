"""The retention tool: purge stored document text past its window, recording each deletion in the
tamper-evident audit trail and cleaning the local provenance copies. Runs offline against a
throwaway store."""

import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from golem import retention
from golem.store import Store


def fresh() -> Store:
    return Store.open("sqlite:///:memory:")


class Retention(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s.create_tenant("a", "A")
        self.s.create_tenant("b", "B")
        self.ta = self.s.tenant("a")
        self.tb = self.s.tenant("b")
        self._uploads = tempfile.TemporaryDirectory()
        self.uploads = Path(self._uploads.name)

    def tearDown(self):
        self.s.close()
        self._uploads.cleanup()

    def _age(self, t, claim, name, iso):
        t.conn.execute(
            "UPDATE documents SET created_at = ? WHERE tenant_id = ? AND claim_id = ? AND name = ?",
            (iso, t.tenant_id, claim, name))
        t.conn.commit()

    def _upload_copy(self, tenant, claim, name):
        folder = self.uploads / tenant / claim
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("copy", encoding="utf-8")

    def test_cutoff_iso(self):
        now = datetime(2027, 1, 31, tzinfo=UTC)
        self.assertEqual(retention.cutoff_iso(30, now), "2027-01-01T00:00:00Z")

    def test_purge_old_across_tenants_records_events_and_cleans_disk(self):
        self.ta.put_documents("C1", {"old.txt": "x", "fresh.txt": "z"})
        self.tb.put_documents("C9", {"old.pdf": "y"})
        self._age(self.ta, "C1", "old.txt", "2020-01-01T00:00:00Z")
        self._age(self.tb, "C9", "old.pdf", "2020-01-01T00:00:00Z")
        self._upload_copy("a", "C1", "old.txt")
        self._upload_copy("b", "C9", "old.pdf")

        now = datetime(2021, 1, 1, tzinfo=UTC)
        summary = retention.purge(self.s, 30, now=now, uploads_root=self.uploads)

        self.assertEqual(summary, {"a": {"C1": ["old.txt"]}, "b": {"C9": ["old.pdf"]}})
        self.assertEqual(self.ta.get_documents("C1"), {"fresh.txt": "z"})   # newer doc kept
        self.assertEqual(self.tb.get_documents("C9"), {})
        self.assertEqual([d.action for d in self.ta.decisions()], ["purge_documents"])
        self.assertEqual(self.ta.verify(), [])
        self.assertEqual(self.tb.verify(), [])
        self.assertFalse((self.uploads / "a" / "C1" / "old.txt").exists())  # disk copy removed

    def test_dry_run_reports_but_deletes_nothing(self):
        self.ta.put_documents("C1", {"old.txt": "x"})
        self._age(self.ta, "C1", "old.txt", "2020-01-01T00:00:00Z")
        now = datetime(2021, 1, 1, tzinfo=UTC)
        summary = retention.purge(self.s, 30, now=now, uploads_root=self.uploads, dry_run=True)
        self.assertEqual(summary, {"a": {"C1": ["old.txt"]}})
        self.assertEqual(self.ta.get_documents("C1"), {"old.txt": "x"})    # still present
        self.assertEqual(self.ta.decisions(), [])                          # no event recorded

    def test_nothing_old_enough_is_a_no_op(self):
        self.ta.put_documents("C1", {"recent.txt": "x"})   # stamped ~now
        now = datetime.now(UTC)
        self.assertEqual(retention.purge(self.s, 3650, now=now, uploads_root=self.uploads), {})

    def test_cli_needs_a_positive_window(self):
        self.assertEqual(retention.main(["--days", "0"]), 2)   # ConfigError -> clean exit code


if __name__ == "__main__":
    unittest.main()
