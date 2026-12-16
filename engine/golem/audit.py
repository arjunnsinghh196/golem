"""The decision trail: an append-only, tamper-evident log of what Golem recommended and what the
adjuster did with it (Achievement 4's audit log; Achievement 9's correction data).

Every line is one decision on one claim: Golem's recommendation, the adjuster's final call, and —
when they differ — the correction and the reason. The log is a hash chain: each entry carries the
SHA-256 of the line before it, so a later edit to any past line breaks the chain and `verify` finds
it. The log never names a real insurer or policyholder beyond what the claim file already holds, and
it is gitignored: claim decisions stay local.

    # record an adjuster's call on a worked file
    python -m golem.audit data/claims/examples/tx-rain-tfpa-001.yaml --decision pay --by maya --reason "agrees with the walk"

    # show the log and check the chain
    python -m golem.audit --show --log data/audit/decisions.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from golem.eval.baseline import GOLD_DECISIONS
from golem.eval.harness import VERDICT_TO_DECISION, cited_clauses
from golem.payout import money
from golem.workfile import WorkFile, work_file

GENESIS = "0" * 64
DEFAULT_LOG = Path("data/audit/decisions.jsonl")


@dataclass
class Entry:
    seq: int
    at: str
    claim_id: str
    actor: str
    action: str                       # "approve" | "edit"
    recommended: dict
    final: dict
    is_correction: bool
    reason: str
    prev_hash: str


def _canonical(entry: dict) -> str:
    """One line, deterministic, so the hash chain can be recomputed and verified."""
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(line: str) -> str:
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def load_log(log_path) -> list[dict]:
    path = Path(log_path)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def _last_hash(entries: list[dict]) -> str:
    return _hash(_canonical(entries[-1])) if entries else GENESIS


def _norm_amount(amount) -> str | None:
    return None if amount is None else str(money(amount))


def record(log_path, claim_id: str, actor: str, decision: str, recommendation: dict,
           *, amount=None, reason: str = "", now: datetime | None = None) -> Entry:
    """Append one decision to the log and return it. `recommendation` is Golem's call
    ({decision, amount, clauses}); `decision`/`amount` are the adjuster's final call."""
    if decision not in GOLD_DECISIONS:
        raise ValueError(f"decision {decision!r} must be one of {GOLD_DECISIONS}")
    path = Path(log_path)
    entries = load_log(path)
    final_amount = _norm_amount(amount)
    changed = (decision != recommendation.get("decision")) or \
              (final_amount is not None and final_amount != recommendation.get("amount"))
    at = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = Entry(
        seq=len(entries) + 1,
        at=at,
        claim_id=claim_id,
        actor=actor or "unknown",
        action="edit" if changed else "approve",
        recommended=recommendation,
        final={"decision": decision, "amount": final_amount},
        is_correction=changed,
        reason=reason,
        prev_hash=_last_hash(entries),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(_canonical(asdict(entry)) + "\n")
    return entry


def verify(log_path) -> list[str]:
    """Check the hash chain and the sequence. Returns a list of problems; empty means the log is
    intact. A changed, inserted or removed line breaks the chain from that point on."""
    entries = load_log(log_path)
    problems: list[str] = []
    prev = GENESIS
    for i, e in enumerate(entries):
        if e.get("seq") != i + 1:
            problems.append(f"line {i + 1}: seq is {e.get('seq')}, expected {i + 1}")
        if e.get("prev_hash") != prev:
            problems.append(f"line {i + 1}: prev_hash does not match the line before it (log was altered)")
        prev = _hash(_canonical(e))
    return problems


def corrections(log_path) -> list[dict]:
    return [e for e in load_log(log_path) if e.get("is_correction")]


# ---------------------------------------------------------------------------
# Recommendation from a worked file


def recommendation(wf: WorkFile) -> dict:
    """Golem's recommendation for a claim, as it goes into the log."""
    if wf.walk is None:
        return {"decision": "", "amount": None, "clauses": [], "escalate": False}
    return {
        "decision": VERDICT_TO_DECISION.get(wf.walk.verdict, ""),
        "amount": str(wf.settlement.net_now) if wf.settlement is not None else None,
        "clauses": sorted(cited_clauses(wf.walk)),
        "escalate": wf.escalation.escalate if wf.escalation is not None else False,
    }


# ---------------------------------------------------------------------------
# Command line


def _show(log_path) -> str:
    entries = load_log(log_path)
    out = [f"Audit log: {log_path}", f"{len(entries)} decision(s), {len(corrections(log_path))} correction(s)."]
    for e in entries:
        tag = "EDIT" if e["is_correction"] else "ok  "
        rec, fin = e["recommended"].get("decision") or "-", e["final"].get("decision") or "-"
        line = f"  #{e['seq']:<3} {e['at']}  {e['claim_id']:<20} {e['actor']:<12} [{tag}] Golem: {rec} -> final: {fin}"
        if e["is_correction"] and e["reason"]:
            line += f"   ({e['reason']})"
        out.append(line)
    problems = verify(log_path)
    out.append("")
    out.append("Chain intact." if not problems else "CHAIN BROKEN:\n  " + "\n  ".join(problems))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Record adjuster decisions on worked claims in a tamper-evident log.")
    p.add_argument("claim", nargs="?", help="claim YAML file to record a decision on")
    p.add_argument("--decision", help=f"the adjuster's final decision: one of {', '.join(GOLD_DECISIONS)}")
    p.add_argument("--amount", help="the adjuster's final amount (optional)")
    p.add_argument("--by", default="unknown", help="who made the decision")
    p.add_argument("--reason", default="", help="why, if it differs from Golem's recommendation")
    p.add_argument("--log", default=str(DEFAULT_LOG), help=f"log file (default: {DEFAULT_LOG})")
    p.add_argument("--show", action="store_true", help="print the log and verify the chain")
    p.add_argument("--from-documents", action="store_true", help="read the claim's facts from its documents")
    p.add_argument("--provider", help="model provider for reading documents")
    args = p.parse_args(argv)

    if args.show:
        print(_show(args.log))
        return 0
    if not args.claim or not args.decision:
        p.error("give a claim file and --decision, or use --show")
    wf = work_file(args.claim, from_documents=args.from_documents, provider=args.provider)
    e = record(args.log, wf.claim_id, args.by, args.decision, recommendation(wf),
               amount=args.amount, reason=args.reason)
    kind = "correction recorded" if e.is_correction else "approval recorded"
    print(f"{kind}: #{e.seq} {e.claim_id} by {e.actor} — Golem recommended "
          f"{e.recommended['decision'] or '-'}, final {e.final['decision']}.")
    print(f"Logged to {args.log}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
