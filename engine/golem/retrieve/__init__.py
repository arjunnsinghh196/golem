"""Find the clauses a claim's facts engage in a policy form.

The coverage walk (`golem.reason.coverage`) decides the verdict. This answers a narrower, reusable
question: given a claim's facts, which clauses of the form are *in play*, and in what state —
settled by the facts we have, or still open on a fact we're missing? It reads the same per-form
map the walk reads, so the two can't drift, and it reuses the walk's `matches` so a condition is
evaluated identically in both places.

What it's for:
  - a quick "clauses this claim touches" index, without running the whole verdict;
  - feeding `golem.escalate` (an open exclusion, a missing peril fact) with the clauses behind it;
  - a check that the form map has an address for every fact a claim raises.

    python -m golem.retrieve data/claims/examples/tx-rain-tfpa-001.yaml
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from golem.cli import cli_entry
from golem.errors import DataError
from golem.ingest import policy as forms
from golem.reason.coverage import CAUSES, QUESTIONS, _about, load_map, matches

# The state a clause is in for this claim.
APPLIES = "applies"          # the facts settle it: this clause bears on the claim
MAY_APPLY = "may_apply"      # it could, but a fact is missing to tell
NOT_APPLIES = "not_applies"  # the facts rule it out (kept only when it was worth checking)

KINDS = ("property", "peril", "carveout", "exclusion", "limit", "settlement", "deductible", "duty")


@dataclass
class Hit:
    clause: str                              # the clause address, e.g. I.perils.3.b
    kind: str                                # one of KINDS
    label: str                               # a human label (peril name, exclusion name, ...)
    state: str                               # applies | may_apply | not_applies
    why: str = ""
    missing: list[str] = field(default_factory=list)   # facts that would resolve a may_apply
    quote: str = ""                          # the form's own words, if the text is on this machine


def _question(fact: str) -> str:
    return QUESTIONS.get(fact, f"What is {fact}?")


def triggered(facts: dict, form_id: str, m: dict | None = None,
              clauses: dict | None = None, include_off: bool = False) -> list[Hit]:
    """Clauses the facts engage, in map order. With include_off, also list clauses that were
    checked and ruled out (useful for showing the work); by default those are dropped."""
    m = m if m is not None else load_map(form_id)
    if clauses is None:
        clauses = forms.load(form_id)
    cause = facts.get("cause")
    if cause is not None and cause not in CAUSES:
        raise ValueError(f"Unknown cause {cause!r}. Known: {', '.join(sorted(CAUSES))}")

    hits: list[Hit] = []

    def quote(addr: str) -> str:
        c = (clauses or {}).get(addr)
        return c.quote() if c else ""

    def add(clause, kind, label, state, why="", missing=None):
        if state == NOT_APPLIES and not include_off:
            return
        hits.append(Hit(clause, kind, label, state, why, list(missing or []), quote(clause)))

    # Property damaged.
    for d in facts.get("damaged") or ["dwelling"]:
        addr = m["property"].get(d)
        name = d.replace("_", " ")
        if addr:
            add(addr, "property", name, APPLIES, f"{name} is covered property")
        else:
            add("", "property", name, MAY_APPLY, f"the map has no address for {name}; check the form")

    # The peril for the cause, with its carve-outs.
    if cause is not None:
        peril = next((p for p in m["perils"] if cause in p["causes"]), None)
        if peril is not None:
            add(peril["clause"], "peril", peril["name"], APPLIES, f"{cause.replace('_', ' ')} is this peril")
            for carve in peril.get("not_covered", []):
                hit, missing = matches(carve["when"], facts)
                if hit:
                    add(carve["clause"], "carveout", peril["name"], APPLIES, carve["why"])
                elif hit is None:
                    add(carve["clause"], "carveout", peril["name"], MAY_APPLY, carve["why"], missing)
                elif _about(carve["when"], cause, facts):
                    add(carve["clause"], "carveout", peril["name"], NOT_APPLIES, carve["why"])
        else:
            info = m.get("no_peril", {}).get(cause)
            if info:
                for c in info["clauses"]:
                    add(c, "peril", cause.replace("_", " "), APPLIES, " ".join(info["why"].split()))
            elif m.get("kind") == "named_perils":
                add(m["insuring_agreement"], "peril", cause.replace("_", " "), APPLIES,
                    "not one of the listed perils")

    # Exclusions.
    for ex in m.get("exclusions", []):
        hit, missing = matches(ex["when"], facts)
        if hit:
            add(ex["clause"], "exclusion", ex["name"], APPLIES, f"the facts meet {ex['name']}")
        elif hit is None:
            add(ex["clause"], "exclusion", ex["name"], MAY_APPLY, f"could meet {ex['name']}", missing)
        else:
            add(ex["clause"], "exclusion", ex["name"], NOT_APPLIES, f"the facts rule out {ex['name']}")

    # Limits (coverage stands but a cost is capped or withheld).
    for lim in m.get("limits", []):
        hit, missing = matches(lim["when"], facts)
        if hit:
            add(lim["clause"], "limit", lim["id"], APPLIES, lim["effect"])
        elif hit is None:
            add(lim["clause"], "limit", lim["id"], MAY_APPLY, lim["effect"], missing)
        else:
            add(lim["clause"], "limit", lim["id"], NOT_APPLIES, lim["effect"])

    # Settlement, the deductible that applies, and the duties — always in play once there's a loss.
    s = m["settlement"]
    add(s["clause"], "settlement", "settlement basis", APPLIES, s["note"])
    peril_for_ded = next((p for p in m["perils"] if cause in p["causes"]), None) if cause else None
    ded = (peril_for_ded or {}).get("deductible", "all_other")
    add(m["deductibles"][ded], "deductible", ded.replace("_", " "), APPLIES, f"the {ded.replace('_', ' ')} deductible")
    for d in m.get("duties", []):
        add(d["clause"], "duty", "duty", APPLIES, d["what"])

    return hits


def open_facts(hits: list[Hit]) -> list[str]:
    """The facts that, if known, would settle a clause currently `may_apply` — as questions."""
    facts: list[str] = []
    for h in hits:
        for f in h.missing:
            q = _question(f)
            if q not in facts:
                facts.append(q)
    return facts


def clause_ids(hits: list[Hit], state: str | None = None) -> list[str]:
    """The clause addresses among the hits (optionally only those in a given state), in order."""
    out: list[str] = []
    for h in hits:
        if h.clause and (state is None or h.state == state) and h.clause not in out:
            out.append(h.clause)
    return out


def retrieve_claim_file(path: str | Path) -> list[Hit]:
    c = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    form = (c.get("policy") or {}).get("form")
    if not form:
        raise DataError(f"{path}: needs policy.form (an id from data/policies/index.yaml)")
    return triggered(c.get("facts") or {}, form)


def render(hits: list[Hit]) -> str:
    mark = {APPLIES: "+", MAY_APPLY: "?", NOT_APPLIES: "-"}
    out = ["Clauses this claim engages:", ""]
    for h in hits:
        head = f" [{mark[h.state]}] {h.kind}: {h.label}" + (f"  [{h.clause}]" if h.clause else "")
        out.append(head)
        if h.why:
            out.append(f"     {h.why}")
        if h.missing:
            out.append(f"     missing: {', '.join(h.missing)}")
        if h.quote:
            out.append(f'     "{h.quote}"')
    opens = open_facts(hits)
    if opens:
        out += ["", "Open on a missing fact:"] + [f"  - {q}" for q in opens]
    return "\n".join(out)


@cli_entry
def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    print(render(retrieve_claim_file(argv[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
