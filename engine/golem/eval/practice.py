"""Score Golem against the practice claims.

Each practice claim (data/claims/practice/*.yaml) carries an `answer`: a decision, an amount, the
clauses it rests on and whether it should go to a senior. The answers were reasoned from the TFPA
form text and Tex. Ins. Code ch. 542, and the amounts were worked out with separate arithmetic,
not taken from Golem's output. They have NOT been reviewed by a licensed adjuster.

This works every claim end to end (coverage walk, deadlines, payout, escalation) as of the claim's
own `as_of` date, which keeps it deterministic, and compares the result with the answer:

  decision   the walk's verdict, mapped the way the eval harness maps it
  amount     the net payable now, to the cent, for pay and pay_in_part
  escalate   whether Golem sends the file to a senior
  citations  every clause in answer.clause_ids is among the clauses the walk cited
  and, when the answer gives them (the grounded claims do):
  full       answer.amount_full: the net owed in full once repairs are done (replacement cost)
  triggers   answer.triggers: escalation codes that must be among Golem's (e.g. weather_unconfirmed)
  interest   answer.interest: Texas statutory interest to date, to the cent

    golem-practice                     # the summary and every disagreement
    golem-practice --all               # one line per claim
    golem-practice --dir path/to/claims
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

import yaml

from golem.cli import utf8_console
from golem.eval.harness import VERDICT_TO_DECISION, cited_clauses
from golem.workfile import work_claim

PRACTICE_DIR = Path(__file__).resolve().parents[2] / "data" / "claims" / "practice"
GROUNDED_DIR = PRACTICE_DIR.parent / "grounded"
INDIA_DIR = PRACTICE_DIR.parent / "india"
CENT = Decimal("0.01")


@dataclass
class Result:
    claim_id: str
    expected: dict
    decision: str = ""
    amount: Decimal | None = None
    escalate: bool = False
    escalate_reasons: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def load(directory: Path = PRACTICE_DIR) -> list[dict]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.yaml"))]


def score(claim: dict) -> Result:
    ans = claim["answer"]
    r = Result(claim_id=str(claim["id"]), expected=ans)
    wf = work_claim(claim, as_of=date.fromisoformat(str(claim["as_of"])))

    r.decision = VERDICT_TO_DECISION.get(wf.walk.verdict, "") if wf.walk else ""
    if r.decision != ans["decision"]:
        r.problems.append(f"decision: Golem {r.decision or '(none)'}, answer {ans['decision']}")

    if ans["decision"] in ("pay", "pay_in_part"):
        if wf.settlement is None:
            r.problems.append(f"amount: Golem computed none ({'; '.join(wf.notes)})")
        else:
            r.amount = wf.settlement.net_now
            want = Decimal(str(ans["amount"])).quantize(CENT)
            if r.amount != want:
                r.problems.append(f"amount: Golem ${r.amount:,}, answer ${want:,}")

    if wf.escalation is not None:
        r.escalate = wf.escalation.escalate
        r.escalate_reasons = [t.code for t in wf.escalation.triggers]
    if r.escalate != bool(ans["escalate"]):
        r.problems.append(f"escalate: Golem {r.escalate} ({', '.join(r.escalate_reasons) or 'no triggers'}), "
                          f"answer {ans['escalate']}")

    if ans.get("amount_full") is not None and wf.settlement is not None:
        full = max(Decimal(0), wf.settlement.pay_full - wf.settlement.prior_payments)
        want = Decimal(str(ans["amount_full"])).quantize(CENT)
        if full != want:
            r.problems.append(f"full: Golem ${full:,} once repaired, answer ${want:,}")

    want_codes = set(ans.get("triggers") or [])
    if want_codes - set(r.escalate_reasons):
        r.problems.append(f"triggers: Golem raised {sorted(r.escalate_reasons)}, answer expects {sorted(want_codes)}")

    if ans.get("delay_money") is not None:
        got = getattr(wf.exposure, "total", None)
        want = Decimal(str(ans["delay_money"])).quantize(CENT)
        if got != want:
            r.problems.append(f"delay money: Golem {got if got is not None else 'none'}, answer {want}")

    if ans.get("interest") is not None:
        got = getattr(wf.exposure, "interest", None) if wf.exposure is not None else None
        want = Decimal(str(ans["interest"])).quantize(CENT)
        if got != want:
            r.problems.append(f"interest: Golem {f'${got:,}' if got is not None else 'none'}, answer ${want:,}")

    if wf.walk is not None:
        # The walk's clauses, and those the payout cites for a cap or a built-in limit.
        cited = cited_clauses(wf.walk)
        if wf.settlement is not None:
            cited |= set(re.findall(r"\(([A-Z][A-Za-z0-9.]*)\)", " ".join(wf.settlement.steps)))
        missing = [c for c in ans.get("clause_ids", []) if c not in cited]
        if missing:
            r.problems.append(f"citations: Golem did not cite {missing}")
    return r


def run(directory: Path = PRACTICE_DIR) -> list[Result]:
    return [score(c) for c in load(directory)]


def summary(results: list[Result]) -> dict[str, int]:
    def agree(prefix: str) -> int:
        return sum(1 for r in results if not any(p.startswith(prefix) for p in r.problems))
    return {
        "claims": len(results),
        "all_agree": sum(r.ok for r in results),
        "decision": agree("decision"),
        "amount": agree("amount"),
        "escalate": agree("escalate"),
        "citations": agree("citations"),
        "extras": agree("full") + agree("triggers") + agree("interest") + agree("delay money") - 3 * len(results),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="golem-practice", description=__doc__.split("\n\n")[0])
    ap.add_argument("--dir", type=Path, default=PRACTICE_DIR)
    ap.add_argument("--all", action="store_true", help="print every claim, not just disagreements")
    args = ap.parse_args(argv)
    utf8_console()

    results = run(args.dir)
    if not results:
        print(f"no practice claims in {args.dir}", file=sys.stderr)
        return 2
    for r in results:
        if args.all or not r.ok:
            amt = f" ${r.amount:,}" if r.amount is not None else ""
            print(f"{'ok  ' if r.ok else 'DIFF'} {r.claim_id:<18} {r.decision}{amt}"
                  f"{'  escalate' if r.escalate else ''}")
            for p in r.problems:
                print(f"       {p}")
    s = summary(results)
    n = s["claims"]
    print(f"\n{s['all_agree']}/{n} claims agree on everything. Decision {s['decision']}/{n}, "
          f"amount {s['amount']}/{n}, escalation {s['escalate']}/{n}, citations {s['citations']}/{n}.")
    return 0 if s["all_agree"] == n else 1


if __name__ == "__main__":
    sys.exit(main())
