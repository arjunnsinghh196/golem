"""Score Golem against the baseline on scored practice claims (Achievement 3).

Each claim file carries an `answer` section written by the reviewing adjuster (see
data/claims/TEMPLATE.yaml): the right decision, whether it should be escalated, and the clause
addresses the decision rests on. For every such claim this runs both the plain-prompt baseline and
the full Golem walk on the same documents, then reports four numbers for each and the gate from
plan.md s.5.

    python -m golem.eval data/claims/examples --provider=groq

Both systems call the model once per claim, so a real run needs GROQ_API_KEY and, past a handful of
claims, a paid Groq tier (the free tier allows ~one call a minute). The numbers are only meaningful
on adjuster-reviewed claims; the two example claims are provisional and unreviewed.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from golem import escalate as esc
from golem.eval.baseline import GOLD_DECISIONS, Prediction, run_baseline
from golem.reason.coverage import Walk, walk_claim_file
from golem.reason.facts import groq_post, load_documents

# Golem's coverage verdict -> the adjuster's decision vocabulary.
VERDICT_TO_DECISION = {
    "covered": "pay",
    "partly_covered": "pay_in_part",
    "not_covered": "deny",
    "need_facts": "need_more_info",
}


@dataclass
class Gold:
    """The reviewing adjuster's answer for one claim, the part the harness can score."""
    claim_id: str
    decision: str
    escalate: bool
    clause_ids: list[str] = field(default_factory=list)


def load_gold(claim: dict) -> Gold | None:
    ans = claim.get("answer")
    if not ans or not str(ans.get("decision", "")).strip():
        return None
    decision = str(ans["decision"]).strip()
    if decision not in GOLD_DECISIONS:
        raise ValueError(f"{claim.get('id', '?')}: answer.decision {decision!r} is not one of {GOLD_DECISIONS}")
    return Gold(
        claim_id=claim.get("id", ""),
        decision=decision,
        escalate=bool(ans.get("escalate", False)),
        clause_ids=[str(c) for c in (ans.get("clause_ids") or [])],
    )


def cited_clauses(w: Walk) -> set[str]:
    """Every clause address Golem's walk points at, from its steps and the duties it lists."""
    out = {s.clause for s in w.steps if s.clause}
    out |= {d.clause for d in w.duties if d.clause}
    return out


def prediction_from_walk(w: Walk) -> Prediction:
    """Shape a coverage walk like a baseline Prediction so the scorer treats both the same."""
    return Prediction(
        decision=VERDICT_TO_DECISION.get(w.verdict, ""),
        # The escalation call comes from the escalate module, so the eval measures the same
        # logic the workbench shows. From a walk alone that's "a fact is missing" -> escalate.
        escalate=esc.assess(walk=w).escalate,
        clause_ids=sorted(cited_clauses(w)),
        source="golem",
    )


def golem_prediction(path, client=None, provider: str | None = None) -> Prediction:
    """Run the full Golem walk on a claim's documents and shape it like a baseline Prediction."""
    w, _ = walk_claim_file(path, from_documents=True, client=client, provider=provider)
    return prediction_from_walk(w)


@dataclass
class Scores:
    n: int = 0
    decision_agreement: float | None = None
    citation_accuracy: float | None = None      # over claims that give gold clause_ids
    escalation_recall: float | None = None       # over claims the adjuster would escalate
    false_escalation_rate: float | None = None   # over claims the adjuster would not escalate
    n_cited: int = 0
    n_should_escalate: int = 0
    n_should_not: int = 0
    errors: int = 0


def _mean(xs: list[float]) -> float | None:
    return sum(xs) / len(xs) if xs else None


def score(pairs: list[tuple[Gold, Prediction]]) -> Scores:
    """The four measures from the Achievement 3 table, computed over (gold, prediction) pairs.

    Citation accuracy counts a claim as right when the system cited every clause the adjuster's
    answer names; it is measured only over claims whose answer gives clause_ids. Escalation recall
    and the false-escalation rate are each measured only over the claims where they apply.
    """
    s = Scores(n=len(pairs))
    agree, cite, recall, false_esc = [], [], [], []
    for gold, pred in pairs:
        if pred.error:
            s.errors += 1
            agree.append(0.0)  # an unusable answer counts as a disagreement, not a skip
        else:
            agree.append(1.0 if pred.decision == gold.decision else 0.0)
        if gold.clause_ids:
            s.n_cited += 1
            cite.append(1.0 if set(gold.clause_ids) <= set(pred.clause_ids) else 0.0)
        if gold.escalate:
            s.n_should_escalate += 1
            recall.append(1.0 if pred.escalate else 0.0)
        else:
            s.n_should_not += 1
            false_esc.append(1.0 if pred.escalate else 0.0)
    s.decision_agreement = _mean(agree)
    s.citation_accuracy = _mean(cite)
    s.escalation_recall = _mean(recall)
    s.false_escalation_rate = _mean(false_esc)
    return s


# ---------------------------------------------------------------------------
# Running a folder


def claim_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.yaml") if p.name != "TEMPLATE.yaml")


def evaluate_folder(folder, provider: str | None = "groq", golem_client=None, baseline_post=None):
    """Run baseline and Golem over every scored claim in `folder`. Returns
    (golem_pairs, baseline_pairs, skipped), where skipped names claims with no gold answer."""
    folder = Path(folder)
    golem_pairs: list[tuple[Gold, Prediction]] = []
    baseline_pairs: list[tuple[Gold, Prediction]] = []
    skipped: list[str] = []
    for path in claim_files(folder):
        claim = yaml.safe_load(path.read_text(encoding="utf-8"))
        gold = load_gold(claim)
        if gold is None:
            skipped.append(path.name)
            continue
        documents = load_documents(path.parent / claim["documents_dir"])
        form_id = (claim.get("policy") or {}).get("form", "")
        baseline_pairs.append((gold, run_baseline(documents, form_id, post=baseline_post or groq_post)))
        golem_pairs.append((gold, golem_prediction(path, client=golem_client, provider=provider)))
    return golem_pairs, baseline_pairs, skipped


# ---------------------------------------------------------------------------
# Output


def _pct(x: float | None) -> str:
    return "  n/a" if x is None else f"{x * 100:5.1f}%"


def _row(label: str, base_v: float | None, golem_v: float | None, target: str) -> str:
    return f"{label.ljust(26)}{_pct(base_v):>10}{_pct(golem_v):>10}   {target}"


def render(golem: Scores, base: Scores, skipped: list[str]) -> str:
    out = ["Eval: Golem vs the plain-prompt baseline", ""]
    out.append(f"Claims scored: {golem.n}" + (f"   (skipped {len(skipped)} with no answer section)" if skipped else ""))
    if golem.n == 0:
        out.append("")
        out.append("No scored claims found. Add an `answer` section (see data/claims/TEMPLATE.yaml).")
        return "\n".join(out)
    out.append("")
    out.append(f"{'Measure'.ljust(26)}{'Baseline':>10}{'Golem':>10}   Target")
    out.append("-" * 72)
    out.append(_row("Decision agreement", base.decision_agreement, golem.decision_agreement,
                    ">=80%, and +15 over baseline"))
    out.append(_row("Citations right", base.citation_accuracy, golem.citation_accuracy,
                    f">=95%   (over {golem.n_cited} claims with cited clauses)"))
    out.append(_row("Escalation recall", base.escalation_recall, golem.escalation_recall,
                    f">=90%   (over {golem.n_should_escalate} to escalate)"))
    out.append(_row("False-escalation rate", base.false_escalation_rate, golem.false_escalation_rate,
                    f"<15%    (over {golem.n_should_not} not to escalate)"))
    out.append("-" * 72)
    if golem.errors or base.errors:
        out.append(f"Unusable answers: baseline {base.errors}, Golem {golem.errors} (counted as disagreements).")
    out.append("")
    out.append(passed_line(golem, base))
    return "\n".join(out)


def passed_line(golem: Scores, base: Scores) -> str:
    da, ba = golem.decision_agreement, base.decision_agreement
    checks = []
    if da is not None and ba is not None:
        checks.append(da >= 0.80 and (da - ba) >= 0.15)
    if golem.citation_accuracy is not None:
        checks.append(golem.citation_accuracy >= 0.95)
    if golem.escalation_recall is not None:
        checks.append(golem.escalation_recall >= 0.90)
    if golem.false_escalation_rate is not None:
        checks.append(golem.false_escalation_rate < 0.15)
    if not checks:
        return "Gate: not enough data to judge."
    return "Gate: " + ("Golem clears every measurable target." if all(checks)
                        else "Golem does not yet clear the bar (plan.md s.5): fix the engine before building the app.")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score Golem against the plain-prompt baseline on scored claims.")
    p.add_argument("folder", help="a folder of claim YAML files with an answer section")
    p.add_argument("--provider", default="groq", help="model provider for both sides (default: groq)")
    args = p.parse_args(argv)
    golem_pairs, baseline_pairs, skipped = evaluate_folder(args.folder, provider=args.provider)
    print(render(score(golem_pairs), score(baseline_pairs), skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
