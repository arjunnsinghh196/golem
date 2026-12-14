"""Work-file tests. Facts are typed into the claim, so nothing calls the model: these check that
the four engines compose and that the two letters are grounded, safe drafts."""

import tempfile
import unittest
from datetime import date
from pathlib import Path

from golem.workfile import (coverage_letter, missing_documents_letter, render, triage, work_file)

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
  - {coverage: dwelling, item: Roof and ceiling, rcv: 3200, depreciation: 500}
  - {coverage: personal_property, item: Mattress, rcv: 900, depreciation: 270}
events: {notice_received: 2027-04-19}
"""

DENIED = """\
id: WF-DENIED
state: TX
summary: Long-term roof wear.
documents_dir: docs
facts: {cause: roof_wear, sudden: false, damaged: [dwelling], vacant_days: 0, intentional: false, mold: false}
policy: {form: tfpa-ho-2024-10}
events: {notice_received: 2027-05-06}
"""

NEEDFACTS = """\
id: WF-NEEDFACTS
state: TX
summary: Cause not yet established.
documents_dir: docs
facts: {damaged: [dwelling], sudden: true}
policy: {form: tfpa-ho-2024-10}
events: {notice_received: 2027-03-01}
"""


def write(tmp: Path, name: str, text: str) -> Path:
    p = tmp / name
    p.write_text(text, encoding="utf-8")
    return p


class Compose(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.tmp = Path(self._d.name)

    def tearDown(self):
        self._d.cleanup()

    def test_covered_file_has_all_four_sections(self):
        wf = work_file(write(self.tmp, "c.yaml", COVERED), as_of=date(2027, 4, 25))
        self.assertEqual(wf.walk.verdict, "covered")
        self.assertIsNotNone(wf.settlement)                 # payout computed
        self.assertTrue(wf.deadlines)                       # deadlines computed
        out = render(wf)
        for heading in ("COVERAGE", "DEADLINES", "PAYOUT", "NEEDS ATTENTION"):
            self.assertIn(heading, out)

    def test_overdue_deadline_is_flagged_at_the_top(self):
        wf = work_file(write(self.tmp, "c.yaml", COVERED), as_of=date(2027, 6, 1))
        self.assertTrue(any(d.status == "overdue" for d in wf.deadlines))
        self.assertTrue(any("OVERDUE" in line for line in triage(wf)))

    def test_need_facts_file_lists_open_questions(self):
        wf = work_file(write(self.tmp, "n.yaml", NEEDFACTS), as_of=date(2027, 3, 10))
        self.assertEqual(wf.walk.verdict, "need_facts")
        self.assertTrue(wf.open_questions)
        self.assertTrue(any("Need before deciding" in line for line in triage(wf)))

    def test_missing_payout_is_noted_not_fatal(self):
        wf = work_file(write(self.tmp, "d.yaml", DENIED), as_of=date(2027, 5, 10))
        self.assertIsNone(wf.settlement)
        self.assertTrue(any("no payout" in n.lower() for n in wf.notes))


class Letters(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.tmp = Path(self._d.name)

    def tearDown(self):
        self._d.cleanup()

    def _wf(self, name, text, as_of):
        return work_file(write(self.tmp, name, text), as_of=as_of)

    def test_letters_are_marked_draft_with_placeholders(self):
        wf = self._wf("c.yaml", COVERED, date(2027, 4, 25))
        for letter in (missing_documents_letter(wf), coverage_letter(wf)):
            self.assertIn("DRAFT", letter)
            self.assertIn("[ Adjuster name", letter)       # left blank for a real person to sign
            self.assertIn("Claim number WF-COVERED", letter)

    def test_coverage_letter_states_the_decision_and_amount(self):
        wf = self._wf("c.yaml", COVERED, date(2027, 4, 25))
        letter = coverage_letter(wf)
        self.assertIn("is covered", letter)
        self.assertIn("Windstorm and Hail", letter)
        self.assertIn("$1,800.00", letter)                 # deductible from the payout, not a clause id
        self.assertNotIn("I.deductibles", letter)          # no raw clause address shown to the policyholder

    def test_denial_letter_gives_reasons_with_clauses(self):
        wf = self._wf("d.yaml", DENIED, date(2027, 5, 10))
        letter = coverage_letter(wf)
        self.assertIn("is not covered", letter)
        self.assertIn("[I.", letter)                       # cites at least one clause address

    def test_missing_docs_letter_requests_open_questions(self):
        wf = self._wf("n.yaml", NEEDFACTS, date(2027, 3, 10))
        letter = missing_documents_letter(wf)
        self.assertTrue(any(q in letter for q in wf.open_questions))

    def test_missing_docs_letter_has_placeholder_when_nothing_open(self):
        wf = self._wf("c.yaml", COVERED, date(2027, 4, 25))
        self.assertFalse(wf.open_questions)
        self.assertIn("no open questions", missing_documents_letter(wf))


if __name__ == "__main__":
    unittest.main()
