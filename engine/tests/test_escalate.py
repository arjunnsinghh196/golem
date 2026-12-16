"""The escalation decision: who decides a file. Built from Walk/Extraction plus lightweight
stand-ins for deadlines and the settlement (assess reads only a few attributes of each)."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from golem import escalate as esc
from golem.reason.coverage import Step, Walk
from golem.reason.facts import Extraction
from golem.workfile import triage, work_file


def deadline(status, title="Decide the claim", cites=("Tex. Ins. Code 542.056",)):
    return SimpleNamespace(status=status, title=title, cites=list(cites))


def settlement(net_now=0, issues=()):
    from decimal import Decimal
    return SimpleNamespace(net_now=Decimal(str(net_now)), issues=list(issues))


class AssessWalk(unittest.TestCase):
    def test_covered_clean_walk_needs_nobody(self):
        e = esc.assess(walk=Walk("C", "f", verdict="covered"))
        self.assertFalse(e.escalate)
        self.assertFalse(e.review)
        self.assertEqual(e.level, "none")

    def test_need_facts_must_escalate(self):
        e = esc.assess(walk=Walk("C", "f", verdict="need_facts", questions=["which peril?"]))
        self.assertTrue(e.escalate)
        self.assertEqual(e.level, "escalate")
        self.assertIn("missing_facts", [t.code for t in e.triggers])

    def test_open_questions_escalate_even_if_verdict_set(self):
        self.assertTrue(esc.assess(walk=Walk("C", "f", verdict="covered", questions=["q"])).escalate)

    def test_confirm_before_paying_is_review_not_escalate(self):
        e = esc.assess(walk=Walk("C", "f", verdict="covered", confirm=["check vacancy"]))
        self.assertTrue(e.review)
        self.assertFalse(e.escalate)
        self.assertEqual(e.level, "review")

    def test_partly_covered_is_review(self):
        e = esc.assess(walk=Walk("C", "f", verdict="partly_covered"))
        self.assertTrue(e.review)
        self.assertFalse(e.escalate)


class AssessOtherSignals(unittest.TestCase):
    def test_document_conflict_must_escalate(self):
        ex = Extraction(conflicts=[{"fact": "cause", "what": "FNOL vs inspection", "quotes": ["a", "b"]}])
        e = esc.assess(walk=Walk("C", "f", verdict="covered"), extraction=ex)
        self.assertTrue(e.escalate)
        self.assertIn("document_conflict", [t.code for t in e.triggers])

    def test_missed_deadline_must_escalate(self):
        e = esc.assess(walk=Walk("C", "f", verdict="covered"), deadlines=[deadline("missed")])
        self.assertTrue(e.escalate)
        t = next(t for t in e.triggers if t.code == "missed_deadline")
        self.assertIn("Tex. Ins. Code 542.056", t.clauses)

    def test_overdue_deadline_must_escalate(self):
        self.assertTrue(esc.assess(deadlines=[deadline("overdue")]).escalate)

    def test_met_deadlines_dont_escalate(self):
        self.assertFalse(esc.assess(deadlines=[deadline("met"), deadline("open")]).escalate)

    def test_payout_issue_is_review(self):
        e = esc.assess(settlement=settlement(net_now=100, issues=["limit looks low"]))
        self.assertTrue(e.review)
        self.assertFalse(e.escalate)

    def test_over_authority_must_escalate(self):
        e = esc.assess(settlement=settlement(net_now=50000), authority=25000)
        self.assertTrue(e.escalate)
        self.assertIn("over_authority", [t.code for t in e.triggers])

    def test_under_authority_is_fine(self):
        self.assertFalse(esc.assess(settlement=settlement(net_now=5000), authority=25000).escalate)

    def test_no_authority_set_means_no_authority_check(self):
        self.assertFalse(esc.assess(settlement=settlement(net_now=5_000_000)).escalate)


class Render(unittest.TestCase):
    def test_none_renders_a_clean_line(self):
        self.assertIn("none", esc.render(esc.assess(walk=Walk("C", "f", verdict="covered"))).lower())

    def test_escalate_names_the_level(self):
        text = esc.render(esc.assess(deadlines=[deadline("missed")]))
        self.assertIn("ESCALATE", text)

    def test_triage_lines_lead_with_must(self):
        e = esc.assess(walk=Walk("C", "f", verdict="covered", confirm=["x"]), deadlines=[deadline("missed")])
        lines = esc.triage_lines(e)
        self.assertTrue(lines[0].startswith("[^]"))      # the must trigger comes first


COVERED = """
id: TX-ESC-COVERED
state: TX
policy: {form: tfpa-ho-2024-10}
facts: {cause: fire, sudden: true, intentional: false, vacant_days: 0, damaged: [dwelling]}
"""

NEEDS_FACTS = """
id: TX-ESC-ASK
state: TX
policy: {form: tfpa-ho-2024-10}
facts: {cause: rain, sudden: true}
"""


class FromWorkFile(unittest.TestCase):
    def _wf(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.yaml"
            p.write_text(text, encoding="utf-8")
            return work_file(p)

    def test_clean_file_does_not_escalate(self):
        wf = self._wf(COVERED)
        self.assertIsNotNone(wf.escalation)
        self.assertFalse(wf.escalation.escalate)

    def test_rain_without_opening_asks_and_escalates(self):
        wf = self._wf(NEEDS_FACTS)
        self.assertTrue(wf.escalation.escalate)
        # Escalation is its own call, not a triage line; triage keeps the operational to-do.
        self.assertTrue(any("opening" in line for line in triage(wf)))


if __name__ == "__main__":
    unittest.main()
