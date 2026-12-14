"""Eval harness tests. The model is stood in for throughout: the baseline and the Golem side both
take an injected `post`, so these check the shaping and the scoring, not live accuracy (that is
measured on adjuster-reviewed claims)."""

import json
import tempfile
import unittest
from pathlib import Path

from golem.eval.baseline import Prediction, parse_baseline, run_baseline
from golem.eval.harness import (Gold, Scores, cited_clauses, evaluate_folder, load_gold,
                                 prediction_from_walk, render, score)
from golem.reason.coverage import Step, Walk


def reply(obj):
    return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(obj)}}]}


# ---------------------------------------------------------------------------


class BaselineParsing(unittest.TestCase):
    def test_decision_escalate_and_clause_addresses(self):
        p = parse_baseline(reply({"decision": "deny", "escalate": True,
                                  "clauses": ["I.perils.3", "the wind-opening rule"]}))
        self.assertEqual(p.decision, "deny")
        self.assertTrue(p.escalate)
        self.assertEqual(p.clause_ids, ["I.perils.3"])          # only the address is picked out
        self.assertEqual(len(p.clauses), 2)

    def test_unknown_decision_is_blanked(self):
        self.assertEqual(parse_baseline(reply({"decision": "maybe"})).decision, "")

    def test_cut_off_and_bad_json(self):
        cut = {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]}
        self.assertTrue(parse_baseline(cut).error)
        bad = {"choices": [{"finish_reason": "stop", "message": {"content": "not json"}}]}
        self.assertTrue(parse_baseline(bad).error)

    def test_run_baseline_uses_injected_post(self):
        p = run_baseline({"a.txt": "x"}, "tfpa-ho-2024-10",
                         post=lambda body: reply({"decision": "pay", "escalate": False, "clauses": []}))
        self.assertEqual(p.decision, "pay")


class GolemShaping(unittest.TestCase):
    def test_verdict_maps_to_decision_and_collects_clauses(self):
        w = Walk("C1", "tfpa", verdict="covered",
                 steps=[Step("q", "yes", clause="I.perils.3"), Step("q", "yes", clause="I.coverage.a")],
                 duties=[Step("d", "notice", clause="I.conditions.3")])
        p = prediction_from_walk(w)
        self.assertEqual(p.decision, "pay")
        self.assertFalse(p.escalate)
        self.assertEqual(p.clause_ids, ["I.conditions.3", "I.coverage.a", "I.perils.3"])

    def test_need_facts_escalates(self):
        p = prediction_from_walk(Walk("C2", "tfpa", verdict="need_facts", questions=["which peril?"]))
        self.assertEqual(p.decision, "need_more_info")
        self.assertTrue(p.escalate)

    def test_cited_clauses_ignores_blank(self):
        w = Walk("C3", "tfpa", steps=[Step("q", "a", clause=""), Step("q", "b", clause="I.exclusions")])
        self.assertEqual(cited_clauses(w), {"I.exclusions"})


class Scoring(unittest.TestCase):
    def pairs(self):
        return [
            (Gold("1", "pay", False, ["I.perils.3"]),
             Prediction(decision="pay", escalate=False, clause_ids=["I.perils.3", "I.coverage.a"])),
            (Gold("2", "deny", True, []),
             Prediction(decision="pay", escalate=False)),
        ]

    def test_all_four_measures(self):
        s = score(self.pairs())
        self.assertEqual(s.decision_agreement, 0.5)          # right on 1 of 2
        self.assertEqual(s.citation_accuracy, 1.0)           # over the 1 claim with gold clauses
        self.assertEqual(s.n_cited, 1)
        self.assertEqual(s.escalation_recall, 0.0)           # missed the one to escalate
        self.assertEqual(s.false_escalation_rate, 0.0)       # didn't over-escalate the other
        self.assertEqual(s.n_should_escalate, 1)
        self.assertEqual(s.n_should_not, 1)

    def test_citation_needs_every_gold_clause(self):
        gold = Gold("1", "deny", False, ["I.perils", "DEF.13"])
        miss = score([(gold, Prediction(decision="deny", clause_ids=["I.perils"]))])
        self.assertEqual(miss.citation_accuracy, 0.0)
        hit = score([(gold, Prediction(decision="deny", clause_ids=["I.perils", "DEF.13", "I.x"]))])
        self.assertEqual(hit.citation_accuracy, 1.0)

    def test_unusable_answer_counts_as_disagreement(self):
        s = score([(Gold("1", "pay", False, []), Prediction(error="model did not return JSON"))])
        self.assertEqual(s.decision_agreement, 0.0)
        self.assertEqual(s.errors, 1)

    def test_measures_are_none_when_no_data(self):
        s = score([(Gold("1", "pay", False, []), Prediction(decision="pay"))])
        self.assertIsNone(s.citation_accuracy)               # no gold clause_ids anywhere
        self.assertIsNone(s.escalation_recall)               # nothing to escalate


COVERED = """\
id: T-COVERED
documents_dir: docs
facts: {cause: rain, wind_opening: true, sudden: true, damaged: [dwelling], vacant_days: 0, intentional: false, mold: false}
policy: {form: tfpa-ho-2024-10}
answer: {decision: pay, escalate: false, clause_ids: [I.perils.3, I.perils.3.b]}
"""

DENIED = """\
id: T-DENIED
documents_dir: docs
facts: {cause: roof_wear, sudden: false, damaged: [dwelling], vacant_days: 0, intentional: false, mold: false}
policy: {form: tfpa-ho-2024-10}
answer: {decision: deny, escalate: false, clause_ids: [I.perils, DEF.13]}
"""

NO_ANSWER = """\
id: T-NOANSWER
documents_dir: docs
facts: {cause: rain, wind_opening: true, sudden: true, damaged: [dwelling]}
policy: {form: tfpa-ho-2024-10}
"""


class EndToEndFolder(unittest.TestCase):
    """A whole folder scored with stand-ins: Golem reads empty facts from the model (so the typed
    facts drive the walk) and the baseline always says 'pay'."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        (root / "docs").mkdir()
        (root / "docs" / "notes.txt").write_text("Placeholder document.", encoding="utf-8")
        (root / "covered.yaml").write_text(COVERED, encoding="utf-8")
        (root / "denied.yaml").write_text(DENIED, encoding="utf-8")
        (root / "noanswer.yaml").write_text(NO_ANSWER, encoding="utf-8")
        self.root = root

    def tearDown(self):
        self.dir.cleanup()

    def test_scores_golem_above_a_pay_everything_baseline(self):
        empty_facts = lambda body: reply({})                 # Golem reads no facts from the model
        always_pay = lambda body: reply({"decision": "pay", "escalate": False, "clauses": []})
        golem_pairs, base_pairs, skipped = evaluate_folder(
            self.root, provider="groq", golem_client=empty_facts, baseline_post=always_pay)
        self.assertEqual(skipped, ["noanswer.yaml"])         # the one with no answer is left out
        self.assertEqual(len(golem_pairs), 2)

        g, b = score(golem_pairs), score(base_pairs)
        self.assertEqual(g.decision_agreement, 1.0)          # Golem: pay on covered, deny on denied
        self.assertEqual(b.decision_agreement, 0.5)          # baseline: pay on both -> wrong on denied
        self.assertEqual(g.citation_accuracy, 1.0)           # cited every gold clause on both
        out = render(g, b, skipped)
        self.assertIn("Decision agreement", out)
        self.assertIn("Claims scored: 2", out)


if __name__ == "__main__":
    unittest.main()
