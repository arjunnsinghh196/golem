"""Walk a property claim through a policy form: is it covered, and on which clauses?

The order an adjuster follows:
  1. What was damaged, and is it covered property?
  2. Was it sudden and accidental (when the form requires it)?
  3. Did a covered peril cause it, and does that peril carve the loss out?
  4. Does an exclusion apply, and is any ensuing loss given back?
  5. What is limited, which deductible applies, how it settles, and the duties to check.

Every step cites a clause address and quotes the form's own text. Facts the walk needs but
doesn't have become questions; facts that only matter for an exclusion become checks to make
before paying.

    python -m golem.reason.coverage data/claims/examples/tx-rain-tfpa-001.yaml
    python -m golem.reason.coverage data/claims/examples/tx-roof-tfpa-001.yaml --from-documents [--provider=groq]
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from golem import endorsements as endorse
from golem.cli import cli_entry
from golem.errors import DataError
from golem.ingest import policy as forms

FORM_RULES = Path(__file__).resolve().parent.parent / "rules" / "forms"

CAUSES = {
    "fire", "lightning", "smoke", "wind", "hail", "rain", "explosion", "aircraft", "vehicle",
    "vandalism", "riot", "theft", "plumbing_leak", "appliance_leak", "freezing", "sewer_backup",
    "roof_wear", "foundation_settling", "flood", "surface_water", "storm_surge", "power_surge",
    "government_order",
    # Perils and causes of the Indian standard home policy (Bharat Griha Raksha) and its kind.
    "earthquake", "landslide", "subsidence", "tsunami", "cyclone", "forest_fire", "impact", "sonic_boom",
    "missile_testing", "terrorism", "water_tank_overflow", "sprinkler_leak", "short_circuit",
    "seepage", "mysterious_disappearance", "war", "nuclear", "pollution",
}

QUESTIONS = {
    "cause": "What caused the damage? (for example rain, wind, hail, plumbing_leak, flood)",
    "sudden": "Did it happen suddenly, as one event, rather than over weeks or months?",
    "wind_opening": "Did wind or hail first make an opening in the roof or a wall that let the rain in?",
    "vacant_days": "Had the home been vacant before the loss, and for how many days in a row?",
    "intentional": "Is there any sign that an insured or someone living there caused the loss on purpose?",
    "smoke_industrial": "Did the smoke come from industrial or agricultural operations?",
    "vehicle_of_occupant": "Was the vehicle owned or driven by someone living at the home?",
    "by_resident": "Was it done by the policyholder, a tenant or someone staying more than 30 days?",
    "mold": "Is there mold?",
    "asbestos": "Is there asbestos in the damaged materials?",
    "code_upgrade": "Does the building code require upgrades as part of the repair?",
}

VERDICTS = {
    "covered": "Covered",
    "partly_covered": "Partly covered",
    "not_covered": "Not covered",
    "need_facts": "Can't decide yet: facts missing",
}


@dataclass
class Step:
    question: str
    answer: str
    clause: str = ""
    quote: str = ""
    outcome: str = "ok"    # ok | fails | unknown | note


@dataclass
class Walk:
    claim_id: str
    form: str
    verdict: str = ""
    peril: str = ""
    steps: list[Step] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)   # needed before a decision
    confirm: list[str] = field(default_factory=list)     # check before paying
    limits: list[str] = field(default_factory=list)
    deductible: str = ""
    settlement: str = ""
    duties: list[Step] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    senior: list[tuple[str, str]] = field(default_factory=list)   # (clause, why) a senior must decide
    endorsements: list[str] = field(default_factory=list)          # endorsement ids applied
    peril_id: str = ""
    peril_rules: dict = field(default_factory=dict)   # peril-level payout rules (aggregate limit, item rules)


def load_map(form_id: str) -> dict:
    path = FORM_RULES / f"{form_id}.yaml"
    if not path.exists():
        raise ValueError(f"No coverage map for form {form_id!r} in golem/rules/forms/")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def map_clauses(m: dict) -> set[str]:
    """Every clause address a map cites, so a test can check each one exists in the form."""
    out = {m["insuring_agreement"], m["settlement"]["clause"]}
    if m.get("exclusions_intro"):
        out.add(m["exclusions_intro"])
    if m.get("sudden_and_accidental"):
        out.add(m["sudden_and_accidental"])
    out |= set(m["property"].values()) | set((m.get("deductibles") or {}).values())
    out |= {d["clause"] for d in (m.get("default_limits") or {}).values()}
    for p in m["perils"]:
        out.add(p["clause"])
        out |= {n["clause"] for n in p.get("not_covered", [])}
        if p.get("aggregate_limit"):
            out.add(p["aggregate_limit"]["clause"])
        out |= {r["clause"] for r in (p.get("item_rules") or {}).values()}
    for v in m.get("no_peril", {}).values():
        out |= set(v["clauses"])
    for e in m.get("exclusions", []):
        out.add(e["clause"])
        out |= set(e.get("ensuing_clauses", []))
    out |= {lim["clause"] for lim in m.get("limits", [])}
    out |= {sl["clause"] for sl in (m.get("special_limits") or {}).values()}
    out |= {d["clause"] for d in m.get("duties", [])}
    return out


def matches(when: dict, facts: dict) -> tuple[bool | None, list[str]]:
    """True, False, or None (can't tell) plus the facts that were missing."""
    missing, result = [], True
    for key, want in when.items():
        have = facts.get(key)
        if have is None:
            missing.append(key)
            continue
        if isinstance(want, list):
            ok = have in want
        elif isinstance(want, dict) and "gt" in want:
            ok = have > want["gt"]
        else:
            ok = have == want
        if not ok:
            return False, []      # one condition definitely fails: the rule doesn't apply
    return (None if missing else result), missing


def _about(when: dict, cause: str, facts: dict) -> bool:
    """Is a carve-out relevant to this claim (worth showing that it was checked)?"""
    want = when.get("cause")
    if want is not None and cause not in (want if isinstance(want, list) else [want]):
        return False
    return any(k in facts for k in when if k != "cause")


def walk(facts: dict, form_id: str, claim_id: str = "", clauses: dict | None = None,
         endorsements=()) -> Walk:
    m = load_map(form_id)
    if clauses is None:
        clauses = forms.load(form_id)
    w = Walk(claim_id, form_id)
    if clauses is None:
        w.warnings.append(f"Form text not on this machine, so no quotes. "
                          f"Run: python -m golem.ingest.policy fetch {form_id}")
    end_text: dict[str, str] = {}
    if endorsements:
        m = endorse.apply(m, endorsements, form_id)
        end_text = endorse.clauses(endorsements, form_id)
        w.endorsements = list(m["endorsements"])
    asks = {**QUESTIONS, **(m.get("questions") or {})}

    def ask(f: str) -> str:
        return asks.get(f, f"What is {f}?")

    def quote(addr: str) -> str:
        if addr in end_text:
            t = end_text[addr]
            return t if len(t) <= 320 else t[:319].rsplit(" ", 1)[0] + " …"
        c = (clauses or {}).get(addr)
        return c.quote() if c else ""

    def step(q, a, addr="", outcome="ok"):
        w.steps.append(Step(q, a, addr, quote(addr) if addr else "", outcome))

    cause = facts.get("cause")
    if cause is None:
        w.verdict = "need_facts"
        w.questions.append(QUESTIONS["cause"])
        return w
    if cause not in CAUSES:
        raise ValueError(f"Unknown cause {cause!r}. Known: {', '.join(sorted(CAUSES))}")

    # 1. Property
    damaged = facts.get("damaged") or ["dwelling"]
    for d in damaged:
        addr = m["property"].get(d)
        if addr:
            step(f"Is the {d.replace('_', ' ')} covered property?", "Yes.", addr)
        else:
            step(f"Is the {d.replace('_', ' ')} covered property?",
                 "Not one of the property types this map knows; check the form.", "", "unknown")
            w.confirm.append(f"Whether {d.replace('_', ' ')} is covered property.")

    # 2. Sudden and accidental
    if m.get("sudden_and_accidental"):
        sudden = facts.get("sudden")
        if cause in ("roof_wear", "foundation_settling", "seepage"):
            sudden = False
        if sudden is False:
            step("Was the loss sudden and accidental?", "No: it developed over time.",
                 m["sudden_and_accidental"], "fails")
            w.verdict = "not_covered"
        elif sudden is None:
            step("Was the loss sudden and accidental?", "Not known yet.", m["sudden_and_accidental"], "unknown")
            w.questions.append(QUESTIONS["sudden"])
        else:
            step("Was the loss sudden and accidental?", "Yes.", m["sudden_and_accidental"])

    # 3. Peril
    peril = next((p for p in m["perils"] if cause in p["causes"]), None)
    if peril is None:
        info = m.get("no_peril", {}).get(cause)
        if info:
            step(f"Is {cause.replace('_', ' ')} a covered peril?", "No. " + " ".join(info["why"].split()),
                 info["clauses"][0], "fails")
            for extra in info["clauses"][1:]:
                step("Where the form mentions it", "Only to leave it out.", extra, "note")
        elif m["kind"] == "named_perils":
            step(f"Is {cause.replace('_', ' ')} a covered peril?", "No: it is not one of the listed perils.",
                 m["insuring_agreement"], "fails")
        w.verdict = "not_covered"
        # Not a listed peril, but an exclusion may still name this cause, and give back a loss that
        # followed it (theft after a flood, fire after a power surge). Only exclusions keyed on the
        # cause apply here; the rest (vacancy, intent) are moot when no peril covers the loss.
        ex = next((e for e in m.get("exclusions", [])
                   if "cause" in e["when"] and matches(e["when"], facts)[0]), None)
        if ex:
            step(f"Does an exclusion apply? ({ex['name']})", "Yes.", ex["clause"], "fails")
            _give_back(w, ex, facts, step)
        return _finish(w, m, None, facts, quote)

    step(f"Is {cause.replace('_', ' ')} a covered peril?", f"Yes: {peril['name']}.", peril["clause"])
    w.peril = peril["name"]
    w.peril_id = peril["id"]
    w.peril_rules = {k: peril[k] for k in ("aggregate_limit", "item_rules") if peril.get(k)}
    for carve in peril.get("not_covered", []):
        hit, missing = matches(carve["when"], facts)
        if hit:
            step("Does the peril itself leave this loss out?", "Yes. " + carve["why"], carve["clause"], "fails")
            w.verdict = "not_covered"
        elif hit is False and _about(carve["when"], cause, facts):
            step("Does the peril itself leave this loss out?", "No. " + carve["why"], carve["clause"])
        elif hit is None and carve.get("confirm"):
            # A rare carve-out the map marks as a check before paying, not a blocking question.
            w.confirm += [ask(f) for f in missing if ask(f) not in w.confirm]
        elif hit is None:
            step("Does the peril itself leave this loss out?", "Depends: " + carve["why"], carve["clause"], "unknown")
            w.questions += [ask(f) for f in missing]
    if w.verdict == "not_covered":
        return _finish(w, m, peril, facts, quote)

    # 4. Exclusions
    excluded = None
    for ex in m.get("exclusions", []):
        hit, missing = matches(ex["when"], facts)
        if hit:
            excluded = ex
            step(f"Does an exclusion apply? ({ex['name']})", "Yes.", ex["clause"], "fails")
            if ex.get("senior"):
                w.senior.append((ex["clause"], " ".join(str(ex["senior"]).split())))
            break
        if hit is None:
            w.confirm += [ask(f) for f in missing if ask(f) not in w.confirm]
    if excluded:
        w.verdict = "not_covered"
        _give_back(w, excluded, facts, step)
        return _finish(w, m, peril, facts, quote)
    step("Does an exclusion apply?", "None found on the facts given." +
         (" Confirm the checks below before paying." if w.confirm else ""), m.get("exclusions_intro", ""))

    if not w.verdict:
        w.verdict = "need_facts" if w.questions else "covered"
    return _finish(w, m, peril, facts, quote)


def _give_back(w: Walk, excluded: dict, facts: dict, step) -> None:
    """An exclusion can give back a loss that followed it. If one did, the claim is partly covered."""
    ensuing = [e for e in facts.get("ensuing") or [] if e in excluded.get("ensuing_covered", [])]
    if ensuing:
        step("Is any loss that followed given back?",
             f"Yes: the {', '.join(ensuing)} damage that followed is covered; the rest is not.",
             excluded["ensuing_clauses"][-1])
        w.verdict = "partly_covered"


def _finish(w: Walk, m: dict, peril: dict | None, facts: dict, quote) -> Walk:
    if w.verdict in ("covered", "partly_covered", "need_facts"):
        for lim in m.get("limits", []):
            hit, _ = matches(lim["when"], facts)
            if hit:
                w.limits.append(f"{lim['effect']} ({lim['clause']})")
        agg = (peril or {}).get("aggregate_limit")
        if agg:
            w.limits.append(f"This peril pays at most ${agg['amount']:,} in the policy period, less any "
                            f"earlier payment for it ({agg['clause']})")
        ded = (peril or {}).get("deductible", "all_other")
        if w.verdict == "partly_covered":
            ded = "all_other"   # the ensuing fire, smoke, explosion or theft
        w.deductible = (m.get("deductibles") or {}).get(ded, "")
        s = m["settlement"]
        w.settlement = f"{s['note']} ({s['clause']})"
        for e in m.get("endorsement_settlement", []):
            w.settlement += f" {e}"
        w.duties = [Step("Duty", d["what"], d["clause"], quote(d["clause"])) for d in m.get("duties", [])]
    # Questions first; a decided "not covered" doesn't need them.
    if w.verdict == "not_covered":
        w.questions, w.confirm = [], []
    w.questions = list(dict.fromkeys(w.questions))
    w.confirm = list(dict.fromkeys(w.confirm))
    return w


def render(w: Walk) -> str:
    mark = {"ok": "+", "fails": "x", "unknown": "?", "note": " "}
    on = w.form + (f" with endorsements {', '.join(e.upper() for e in w.endorsements)}" if w.endorsements else "")
    out = [f"Claim {w.claim_id} | coverage walk on {on}", "",
           f"Verdict: {VERDICTS[w.verdict]}" + (f" (peril: {w.peril})" if w.peril else ""), ""]
    for s in w.steps:
        out.append(f" [{mark[s.outcome]}] {s.question}")
        out.append(f"     {s.answer}" + (f"  [{s.clause}]" if s.clause else ""))
        if s.quote:
            out.append(f'     "{s.quote}"')
    if w.questions:
        out += ["", "Ask before deciding:"] + [f"  - {q}" for q in w.questions]
    if w.confirm:
        out += ["", "Confirm before paying:"] + [f"  - {q}" for q in w.confirm]
    if w.limits:
        out += ["", "Limits:"] + [f"  - {x}" for x in w.limits]
    if w.settlement:
        out += ["", f"Deductible: {w.deductible or 'none in this form'}", f"Settlement: {w.settlement}"]
    if w.duties:
        out += ["", "Duties to check:"] + [f"  - {d.answer} [{d.clause}]" for d in w.duties]
    if w.warnings:
        out += [""] + [f"Note: {x}" for x in w.warnings]
    out += ["", "A licensed adjuster makes the coverage decision; this shows the clauses it rests on."]
    return "\n".join(out)


def walk_claim(claim: dict, *, documents: dict[str, str] | None = None, client=None,
               provider: str | None = None):
    """Walk an already-loaded claim dict. With `documents`, facts come from them first; facts typed
    into the claim override them (an adjuster's correction wins). The file and store paths both
    land here."""
    form = (claim.get("policy") or {}).get("form")
    if not form:
        raise DataError("claim needs policy.form (an id from data/policies/index.yaml)")
    facts = claim.get("facts") or {}
    extraction = None
    if documents is not None:
        from golem.reason.facts import extract
        extraction = extract(documents, client, provider)
        facts = {**extraction.values(), **{k: v for k, v in facts.items() if v is not None}}
    ends = (claim.get("policy") or {}).get("endorsements") or ()
    return walk(facts, form, claim.get("id", ""), endorsements=ends), extraction


def walk_claim_file(path: str | Path, from_documents: bool = False, client=None, provider: str | None = None):
    """Walk a claim file, loading its documents from disk when from_documents is set."""
    c = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not (c.get("policy") or {}).get("form"):
        raise DataError(f"{path}: needs policy.form (an id from data/policies/index.yaml)")
    documents = None
    if from_documents:
        from golem.reason.facts import load_claim_documents
        _, documents = load_claim_documents(path)
    return walk_claim(c, documents=documents, client=client, provider=provider)


@cli_entry
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    from_documents = "--from-documents" in argv
    provider = next((a.split("=", 1)[1] for a in argv if a.startswith("--provider=")), None)
    args = [a for a in argv if a != "--from-documents" and not a.startswith("--provider=")]
    if len(args) != 1:
        print(__doc__)
        return 2
    w, extraction = walk_claim_file(args[0], from_documents, provider=provider)
    if extraction is not None:
        from golem.reason.facts import render as render_facts
        print(render_facts(extraction), end="\n\n")
    print(render(w))
    return 0


if __name__ == "__main__":
    sys.exit(main())
