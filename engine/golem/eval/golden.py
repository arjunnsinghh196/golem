"""The deterministic golden eval: score the engine against a versioned, hand-authored answer key.

Unlike golem.eval (the model-driven harness, which scores fact extraction and needs a paid Groq
tier), this scores only the DETERMINISTIC engine — the coverage walk on explicit facts, the deadline
maths and the payout maths. No model, no API key, reproducible to the cent and the day. It is the
regression gate: if a change to the rules or the maths moves a real outcome, a case here fails until
the expected value is updated on purpose (and `version` bumped).

    python -m golem.eval.golden                    # the bundled set
    python -m golem.eval.golden path/to/golden.yaml

Each case names a `kind` (coverage, deadlines or payout), explicit inputs, and the expected outcome.
See data/eval/golden.yaml.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from golem import deadlines as dl
from golem import payout as pay
from golem.cli import cli_entry
from golem.errors import DataError
from golem.ingest import policy as forms
from golem.reason import coverage as cov

GOLDEN = Path(__file__).resolve().parent.parent.parent / "data" / "eval" / "golden.yaml"


@dataclass
class Result:
    case_id: str
    kind: str
    failures: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


def _iso(value: str, what: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise DataError(f"bad date {value!r} for {what}: use YYYY-MM-DD") from None


def score_coverage(case: dict) -> list[str]:
    clauses = forms.load(case["form"])
    w = cov.walk(case["facts"], case["form"], case.get("id", ""), clauses=clauses)
    cited = {s.clause for s in w.steps if s.clause} | {d.clause for d in w.duties if d.clause}
    exp = case["expect"]
    fails = []
    if w.verdict != exp["verdict"]:
        fails.append(f"verdict: got {w.verdict!r}, expected {exp['verdict']!r}")
    missing = [c for c in exp.get("clause_ids", []) if c not in cited]
    if missing:
        fails.append(f"missing cited clauses: {missing}")
    for cite in exp.get("limits_cite", []):
        if not any(cite in lim for lim in w.limits):
            fails.append(f"missing limit citation: {cite}")
    if "deductible" in exp:
        # Named by the map's key (wind_hail, all_other); compared as the clause it resolves to.
        want = cov.load_map(case["form"])["deductibles"].get(exp["deductible"])
        if want is None:
            raise DataError(f"case {case.get('id', '?')!r}: unknown deductible {exp['deductible']!r}")
        if w.deductible != want:
            fails.append(f"deductible: got {w.deductible or 'none'!r}, expected {want!r}")
    return fails


def score_deadlines(case: dict) -> list[str]:
    claim = dl.Claim.from_dict(case)
    as_of = _iso(case["as_of"], f"{case.get('id', '?')}.as_of")
    got = {d.id: d for d in dl.compute(claim, as_of)}
    fails = []
    for exp in case["expect"]:
        d = got.get(exp["id"])
        if d is None:
            fails.append(f"{exp['id']}: no such deadline")
            continue
        for fieldname in ("due", "act_by"):
            want = _iso(exp[fieldname], f"{exp['id']}.{fieldname}")
            if getattr(d, fieldname) != want:
                fails.append(f"{exp['id']}.{fieldname}: got {getattr(d, fieldname)}, expected {want}")
        if d.status != exp["status"]:
            fails.append(f"{exp['id']}.status: got {d.status!r}, expected {exp['status']!r}")
        for num in ("late_by", "days_to_act", "days_left"):
            if num in exp and getattr(d, num) != exp[num]:
                fails.append(f"{exp['id']}.{num}: got {getattr(d, num)}, expected {exp[num]}")
    return fails


def score_payout(case: dict) -> list[str]:
    pol = pay.Policy.from_dict(case["policy"])
    items = [pay.LineItem.from_dict(i) for i in case["estimate"]]
    s = pay.settle(pol, items, state=case.get("state"),
                   total_loss_dwelling=bool(case.get("total_loss_dwelling", False)),
                   prior_payments=case.get("prior_payments", 0))
    exp = case["expect"]
    fails = []
    for name, got in (("net_now", s.net_now), ("held_back", s.held_back)):
        if name in exp and got != pay.money(exp[name]):
            fails.append(f"{name}: got {got}, expected {pay.money(exp[name])}")
    for letter, fields in (exp.get("coverages") or {}).items():
        c = s.coverages.get(letter)
        if c is None:
            fails.append(f"coverage {letter}: not in the settlement")
            continue
        for fieldname, want in fields.items():
            got = getattr(c, fieldname)
            if fieldname == "capped":
                if bool(got) != bool(want):
                    fails.append(f"{letter}.capped: got {got}, expected {want}")
            elif got != pay.money(want):
                fails.append(f"{letter}.{fieldname}: got {got}, expected {pay.money(want)}")
    return fails


SCORERS = {"coverage": score_coverage, "deadlines": score_deadlines, "payout": score_payout}


def load_golden(path: Path) -> dict:
    if not path.exists():
        raise DataError(f"no golden set at {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not data.get("cases"):
        raise DataError(f"{path} has no cases")
    return data


def run(data: dict) -> list[Result]:
    results = []
    for case in data["cases"]:
        kind = case.get("kind")
        scorer = SCORERS.get(kind)
        if scorer is None:
            raise DataError(f"case {case.get('id', '?')!r}: unknown kind {kind!r} "
                            f"(expected one of {sorted(SCORERS)})")
        r = Result(case.get("id", "?"), kind)
        r.failures = scorer(case)
        results.append(r)
    return results


def render(version: str, results: list[Result]) -> str:
    passed = sum(r.ok for r in results)
    out = [f"Golden eval (deterministic) - set {version}", ""]
    for r in results:
        mark = "PASS" if r.ok else "FAIL"
        out.append(f"  [{mark}] {r.case_id}  ({r.kind})")
        for f in r.failures:
            out.append(f"         - {f}")
    out += ["", f"{passed}/{len(results)} cases pass."]
    if passed != len(results):
        out.append("A failing case means the engine's outcome moved. If on purpose, update the "
                    "expected value in golden.yaml and bump `version`.")
    return "\n".join(out)


@cli_entry
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score the deterministic engine against the golden set.")
    p.add_argument("path", nargs="?", default=str(GOLDEN), help=f"golden YAML (default: {GOLDEN})")
    args = p.parse_args(argv)
    data = load_golden(Path(args.path))
    results = run(data)
    print(render(str(data.get("version", "?")), results))
    return 0 if all(r.ok for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
