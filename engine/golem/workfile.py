"""Work a whole claim file end to end (Achievement 4, the demo spine).

A junior shouldn't have to run four commands and stitch the output together. This composes the
pieces Golem already has for one claim:

  facts from the documents  ->  coverage walk  ->  deadlines  ->  payout

into a single adjuster worksheet, and drafts the two letters an adjuster sends: a
missing-documents request and a coverage letter, each citing the clauses behind it.

    python -m golem.workfile data/claims/examples/tx-rain-tfpa-001.yaml
    python -m golem.workfile data/claims/examples/tx-roof-tfpa-001.yaml --from-documents --provider=groq --letters

Nothing here decides anything a person shouldn't: the worksheet shows the clauses and the maths, and
the letters are drafts a licensed adjuster reviews and signs. The coverage decision stays theirs.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from golem import deadlines as dl
from golem import escalate as esc
from golem import irdai, tppca
from golem import payout as po
from golem import weather as wx
from golem.cli import cli_entry
from golem.currency import localize
from golem.reason import coverage as cov
from golem.reason.facts import Extraction
from golem.reason.facts import render as render_facts

VERDICT_DECISION = {
    "covered": "this loss is covered",
    "partly_covered": "this loss is partly covered",
    "not_covered": "this loss is not covered",
    "need_facts": "we cannot decide coverage yet",
}


@dataclass
class WorkFile:
    claim_id: str
    state: str
    summary: str
    as_of: date
    walk: cov.Walk | None = None
    extraction: Extraction | None = None
    deadlines: list[dl.Deadline] = field(default_factory=list)
    claim_dict: dict | None = None
    settlement: po.Settlement | None = None
    escalation: esc.Escalation | None = None
    weather: wx.WeatherCheck | None = None
    exposure: tppca.Exposure | irdai.Exposure | None = None
    currency: str = "USD"
    notes: list[str] = field(default_factory=list)   # why a section is missing

    @property
    def urgent_deadlines(self) -> list[dl.Deadline]:
        return [d for d in self.deadlines if d.status in ("overdue", "missed") or d.urgent]

    @property
    def open_questions(self) -> list[str]:
        return list(self.walk.questions) if self.walk else []

    @property
    def confirm_before_paying(self) -> list[str]:
        return list(self.walk.confirm) if self.walk else []


def work_claim(claim: dict, as_of: date | None = None, from_documents: bool = False,
               documents: dict[str, str] | None = None, client=None,
               provider: str | None = None) -> WorkFile:
    """Work an already-loaded claim dict end to end. When from_documents is set, `documents`
    ({name: text}) supplies the facts. The file path and the store path both land here."""
    as_of = as_of or date.today()
    wf = WorkFile(
        claim_id=str(claim.get("id", "?")),
        state=str(claim.get("state", "")).upper(),
        summary=str(claim.get("summary", "")).strip(),
        as_of=as_of,
    )

    form = (claim.get("policy") or {}).get("form")
    fmap = cov.load_map(form) if form else {}
    wf.currency = str(fmap.get("currency") or "USD")
    # A building claim under a reinstatement-value form: India's 7-day decision timeline doesn't
    # apply to it (IRDAI Master Circular 2024, Part C, V.4.5). A flag typed into the file wins.
    rb = set(fmap.get("reinstatement_basis") or ())
    flags = claim.get("flags") or {}
    if rb and "reinstatement_basis" not in flags and any(i.get("coverage") in rb for i in claim.get("estimate") or []):
        claim = {**claim, "flags": {**flags, "reinstatement_basis": True}}

    # Coverage walk (and facts, if reading from documents).
    if form:
        wf.walk, wf.extraction = cov.walk_claim(
            claim, documents=documents if from_documents else None, client=client, provider=provider)
    else:
        wf.notes.append("No policy form in the file, so no coverage walk.")

    # Deadlines.
    if claim.get("state") and claim.get("events"):
        c = dl.Claim.from_dict(claim)
        wf.deadlines = dl.compute(c, as_of)
    else:
        wf.notes.append("No state or no events in the file, so no deadlines.")

    # Payout. The deductible is the one the coverage walk chose (wind/hail or all other perils),
    # when the policy lists more than one.
    if claim.get("policy") and claim.get("estimate"):
        try:
            wf.claim_dict, wf.settlement = po.settle_claim(
                claim, _deductible_key(wf.walk, claim), wf.walk.peril_rules if wf.walk else None)
        except (ValueError, KeyError) as e:
            wf.notes.append(f"Payout not computed: {e}")
    else:
        wf.notes.append("No estimate in the file, so no payout.")

    # Weather: does NOAA's record of storms support a wind, hail or flood cause?
    if (claim.get("facts") or {}).get("cause") in wx.EVENTS_FOR_CAUSE:
        wf.weather = wx.check_claim(claim)

    # Late-payment exposure: Texas prompt-payment interest once an amount owed is known (an
    # appraisal award, say); in India, IRDAI's interest and per-day penalties.
    if wf.state == "IN":
        wf.exposure = irdai.for_claim(claim, as_of, wf.settlement, wf.deadlines)
    else:
        ded = wf.settlement.deductible if wf.settlement is not None else None
        wf.exposure = tppca.for_claim(claim, as_of, ded)

    # Who decides: consolidate the escalation signals once the pieces are in.
    authority = None
    settings = claim.get("settings") or {}
    if "authority_limit" in settings:
        authority = float(settings["authority_limit"])
    wf.escalation = esc.from_workfile(wf, authority=authority)
    for t in wf.escalation.triggers:
        t.detail = localize(t.detail, wf.currency)

    return wf


def _deductible_key(walk: cov.Walk | None, claim: dict) -> str | None:
    """The form map's key ('wind_hail', 'all_other') for the deductible clause the walk chose."""
    form = (claim.get("policy") or {}).get("form")
    if walk is None or not walk.deductible or not form:
        return None
    return next((k for k, v in (cov.load_map(form).get("deductibles") or {}).items() if v == walk.deductible), None)


def work_file(path, as_of: date | None = None, from_documents: bool = False,
              client=None, provider: str | None = None) -> WorkFile:
    """Work a claim file end to end, loading its documents from disk when from_documents is set."""
    path = Path(path)
    claim = yaml.safe_load(path.read_text(encoding="utf-8"))
    documents = None
    if from_documents and (claim.get("policy") or {}).get("form"):
        from golem.reason.facts import load_claim_documents
        _, documents = load_claim_documents(path)
    return work_claim(claim, as_of=as_of, from_documents=from_documents,
                      documents=documents, client=client, provider=provider)


# ---------------------------------------------------------------------------
# The worksheet


def _rule(ch: str = "=") -> str:
    return ch * 78


def triage(wf: WorkFile) -> list[str]:
    """The short 'what needs attention now' list at the top of the sheet: the operational to-dos.
    Who-decides (escalate / review) is a separate call — see wf.escalation and the WHO DECIDES
    block — so the two don't double-report the same signal."""
    out: list[str] = []
    for d in wf.urgent_deadlines:
        if d.status == "missed":
            out.append(f"[!] MISSED: {d.title} (was due {d.due:%d %b}).")
        elif d.status == "overdue":
            out.append(f"[!] OVERDUE: {d.title}, {d.late_by} day(s) past due.")
        else:
            out.append(f"[!] Act now: {d.title}, safe date in {d.days_to_act} day(s).")
    for q in wf.open_questions:
        out.append(f"[?] Need before deciding: {q}")
    for c in wf.confirm_before_paying:
        out.append(f"[~] Confirm before paying: {c}")
    if not out:
        out.append("Nothing flagged for immediate action.")
    return out


def render(wf: WorkFile) -> str:
    out = [_rule(), f"Golem worksheet | claim {wf.claim_id} | "
           f"{dl.STATE_NAMES.get(wf.state, wf.state)} | as of {wf.as_of:%a %d %b %Y}", _rule()]
    if wf.summary:
        out += ["", wf.summary]
    out += ["", "NEEDS ATTENTION", "-" * 15] + triage(wf)

    if wf.escalation is not None and wf.escalation.review:
        out += ["", _rule("-"), "WHO DECIDES", _rule("-"), "", esc.render(wf.escalation)]

    if wf.extraction is not None:
        out += ["", _rule("-"), "FACTS FROM THE DOCUMENTS", _rule("-"), "", render_facts(wf.extraction)]

    if wf.walk is not None:
        out += ["", _rule("-"), "COVERAGE", _rule("-"), "", cov.render(wf.walk)]

    if wf.deadlines:
        out += ["", _rule("-"), "DEADLINES", _rule("-"), "",
                dl.render(dl.Claim(wf.claim_id, wf.state), wf.as_of, wf.deadlines)]

    if wf.settlement is not None and wf.claim_dict is not None:
        out += ["", _rule("-"), "PAYOUT", _rule("-"), "", po.render(wf.claim_dict, wf.settlement)]

    if wf.exposure is not None:
        text = irdai.render(wf.exposure) if isinstance(wf.exposure, irdai.Exposure) else tppca.render(wf.exposure)
        out += ["", _rule("-"), "LATE-PAYMENT EXPOSURE", _rule("-"), "", text]

    if wf.weather is not None:
        out += ["", _rule("-"), f"WEATHER ({wf.weather.source})", _rule("-"), "", wf.weather.summary()]
        out += [f"  - {e.describe()}" for e in wf.weather.events[:5]]
        if wf.weather.events:
            _, name, url = wx.source_for(wf.state)
            out.append(f"  Source: {name}, {url}")

    if wf.notes:
        out += ["", _rule("-"), "NOT IN THIS FILE", _rule("-")] + [f"  - {n}" for n in wf.notes]

    out += ["", _rule(), "Draft letters: run again with --letters.",
            "A licensed adjuster makes the coverage decision and signs what goes out.", _rule()]
    return localize("\n".join(out), wf.currency)


# ---------------------------------------------------------------------------
# Draft letters
#
# These are DRAFTS with placeholders, for a licensed adjuster to review, fill in and sign. They
# carry no real letterhead and name no real insurer: the firm, the adjuster and the addressee are
# left as bracketed fields on purpose.


_LETTERHEAD = [
    "[ Adjusting firm letterhead ]",
    "",
    "[ Date ]",
    "",
    "[ Policyholder name ]",
    "[ Policyholder mailing address ]",
    "",
]


def _draft_banner(kind: str) -> list[str]:
    return [_rule(), f"DRAFT {kind} — for the adjuster to review, complete and sign. Not yet sent.", _rule(), ""]


def _ref_block(wf: WorkFile) -> list[str]:
    return [f"Re:  Claim number {wf.claim_id}",
            "     Date of loss [ date of loss ]",
            "     Policy number [ policy number ]", ""]


def _decisive_steps(walk: cov.Walk) -> list[cov.Step]:
    """The steps a letter should quote: the reasons a loss is limited or denied, or the peril that
    makes it covered."""
    if walk.verdict == "not_covered":
        picks = [s for s in walk.steps if s.outcome == "fails"]
    else:
        picks = [s for s in walk.steps if s.outcome == "ok" and "peril" in s.question.lower()]
    return picks or [s for s in walk.steps if s.clause]


def missing_documents_letter(wf: WorkFile) -> str:
    out = _draft_banner("missing-documents request") + list(_LETTERHEAD) + _ref_block(wf)
    out.append("Dear [ Policyholder ],")
    out.append("")
    out.append("Thank you for reporting this claim. To continue reviewing it we still need the "
               "following. Please send what you can at your earliest convenience.")
    out.append("")
    items = list(wf.open_questions)
    if items:
        for q in items:
            out.append(f"  - {q}")
    else:
        out.append("  - [ The coverage review found no open questions. Add the standard items you "
                   "request, e.g. a completed proof of loss, photos and any repair estimates. ]")
    out.append("")
    out.append("Sending these promptly helps us meet the deadlines that apply to your claim. If you "
               "have questions, please contact me using the details below.")
    out += ["", "Sincerely,", "", "[ Adjuster name, license number ]", "[ Adjusting firm, phone, email ]"]
    return "\n".join(out)


def coverage_letter(wf: WorkFile) -> str:
    walk = wf.walk
    out = _draft_banner("coverage letter") + list(_LETTERHEAD) + _ref_block(wf)
    out.append("Dear [ Policyholder ],")
    out.append("")
    if walk is None:
        out.append("[ No coverage review was available for this file. ]")
        return "\n".join(out)

    decision = VERDICT_DECISION.get(walk.verdict, "we have reviewed your claim")
    if walk.verdict in ("covered", "partly_covered"):
        peril = f" as a loss caused by {walk.peril}" if walk.peril else ""
        out.append(f"We have reviewed your claim and, based on the information so far, {decision}{peril}, "
                   "under the terms of your policy.")
    elif walk.verdict == "not_covered":
        out.append(f"We have reviewed your claim and, based on the information so far, {decision} "
                   "under the terms of your policy, for the reason(s) below.")
    else:
        out.append(f"We have reviewed your claim and {decision}. We are still missing information "
                   "needed to make a decision (see the separate request), and we reserve all rights "
                   "under the policy in the meantime.")

    steps = _decisive_steps(walk)
    if steps:
        out += ["", "The policy language this rests on:"]
        for s in steps:
            out.append(f"  - {s.answer}  [{s.clause}]")
            if s.quote:
                out.append(f'      “{s.quote}”')

    if walk.verdict in ("covered", "partly_covered"):
        if walk.settlement:
            out += ["", f"How the claim settles: {walk.settlement}"]
        if wf.settlement is not None:
            out.append(f"Your deductible: {wf.settlement.deductible_note}.")
            out.append(f"Amount payable now, net of the deductible: ${wf.settlement.net_now:,}. "
                       f"[ confirm against the estimate before issuing payment ]")
        else:
            out.append("Your deductible: [ see the policy declarations ].")
        if walk.confirm:
            out += ["", "Before payment is issued we will confirm:"] + [f"  - {c}" for c in walk.confirm]

    out += ["", "If you disagree with this determination or have more information for us to consider, "
            "please contact me. [ Add any appraisal, complaint or appeal rights required in your state. ]"]
    out += ["", "Sincerely,", "", "[ Adjuster name, license number ]", "[ Adjusting firm, phone, email ]"]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Command line


@cli_entry
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Work a claim file end to end into one worksheet, and draft its letters.")
    p.add_argument("claim", help="path to a claim YAML file")
    p.add_argument("--as-of", help="date to measure deadlines from, YYYY-MM-DD (default: today)")
    p.add_argument("--from-documents", action="store_true", help="read the facts from the claim's documents")
    p.add_argument("--provider", help="model provider for reading documents (groq or anthropic)")
    p.add_argument("--letters", action="store_true", help="also print the two draft letters")
    args = p.parse_args(argv)
    as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()
    wf = work_file(args.claim, as_of=as_of, from_documents=args.from_documents, provider=args.provider)
    print(render(wf))
    if args.letters:
        print("\n\n" + missing_documents_letter(wf))
        print("\n\n" + coverage_letter(wf))
    return 0


if __name__ == "__main__":
    sys.exit(main())
