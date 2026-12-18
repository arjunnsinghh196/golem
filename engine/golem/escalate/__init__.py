"""Decide when the rules don't settle a claim and a senior adjuster must step in.

Golem never overrules a person. Where a file is ambiguous, out of a junior's authority, or the
law exposes the firm, Golem's job is to say so plainly and hand the decision up — not to guess.
The signals are already scattered through the worksheet: the coverage walk leaves open questions
and confirm-before-paying flags, the fact reader flags documents that disagree, the deadline engine
knows what is overdue, the payout knows its own soft spots. This turns them into one call, with the
reason and the clauses behind each.

Two levels:
  - **escalate** — a senior *must* decide (a `must` trigger). Golem can't responsibly stand behind
    an answer: facts are missing, documents conflict, a statutory deadline is blown, the amount
    is over the handler's authority, or the form map marks the outcome as a senior's call (an
    intentional-loss denial, with its innocent-insured exception and investigations referral).
  - **review** — a senior *should* look (a `should` trigger). Golem has an answer, but it rests on
    a judgement call: an exclusion that can't be confirmed, a split (partly-covered) loss, a payout
    the engine couldn't fully compute.

Nothing here decides coverage; it decides who decides.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from golem import deadlines as dl
    from golem import payout as po
    from golem import tppca
    from golem import weather as wx
    from golem.reason.coverage import Walk
    from golem.reason.facts import Extraction
    from golem.workfile import WorkFile

MUST = "must"       # a senior must decide -> escalate
SHOULD = "should"   # a senior should review -> review


@dataclass
class Trigger:
    code: str                                # a stable slug, e.g. "missing_facts"
    severity: str                            # must | should
    detail: str                              # one line a person can read
    clauses: list[str] = field(default_factory=list)


@dataclass
class Escalation:
    triggers: list[Trigger] = field(default_factory=list)

    @property
    def escalate(self) -> bool:
        """True when a senior must decide (any `must` trigger)."""
        return any(t.severity == MUST for t in self.triggers)

    @property
    def review(self) -> bool:
        """True when a senior should at least review (any trigger at all)."""
        return bool(self.triggers)

    @property
    def level(self) -> str:
        return "escalate" if self.escalate else ("review" if self.review else "none")

    def reasons(self, severity: str | None = None) -> list[str]:
        return [t.detail for t in self.triggers if severity is None or t.severity == severity]


def _dedupe(seq):
    return list(dict.fromkeys(seq))


def assess(walk: Walk | None = None, extraction: Extraction | None = None,
           deadlines: list[dl.Deadline] | None = None, settlement: po.Settlement | None = None,
           authority: float | None = None, weather: wx.WeatherCheck | None = None,
           exposure: tppca.Exposure | None = None) -> Escalation:
    """Weigh the signals from a worked file into one escalation call. Every argument is optional,
    so the same logic serves the eval (which has only a Walk) and the full worksheet."""
    e = Escalation()

    if walk is not None:
        # Can't decide without a fact: the walk is blocked or still asking.
        if walk.verdict == "need_facts" or walk.questions:
            unknown = _dedupe([s.clause for s in walk.steps if s.outcome == "unknown" and s.clause])
            detail = "Coverage can't be decided yet: facts are missing."
            if walk.questions:
                detail = (f"Coverage can't be decided yet: {len(walk.questions)} open "
                          f"question(s) to answer first.")
            e.triggers.append(Trigger("missing_facts", MUST, detail, unknown))
        # The form map marks some outcomes as a senior's call (an intentional-loss denial).
        for clause, why in walk.senior:
            e.triggers.append(Trigger("senior_decision", MUST, why, [clause]))
        # Covered, but only after a check the adjuster must make first.
        if walk.confirm:
            e.triggers.append(Trigger(
                "confirm_before_paying", SHOULD,
                f"{len(walk.confirm)} item(s) to confirm before paying (a possible exclusion).",
                _dedupe([s.clause for s in walk.steps if s.outcome == "unknown" and s.clause])))
        # A split loss (some covered, some not) is a judgement call to word carefully.
        if walk.verdict == "partly_covered":
            e.triggers.append(Trigger(
                "partly_covered", SHOULD,
                "The loss is only partly covered; the split needs a senior's wording.",
                _dedupe([s.clause for s in walk.steps if s.outcome == "fails" and s.clause])))
        # The map couldn't classify something it was asked about.
        unmapped = [s for s in walk.steps if s.outcome == "unknown" and not s.clause]
        if unmapped:
            e.triggers.append(Trigger(
                "coverage_unmapped", SHOULD,
                "The form map didn't cover part of this loss; check the form by hand.", []))

    if extraction is not None and extraction.conflicts:
        facts = ", ".join(c.get("fact", "?") for c in extraction.conflicts)
        e.triggers.append(Trigger(
            "document_conflict", MUST,
            f"The documents disagree on {facts}; a person has to settle the facts.", []))

    if deadlines:
        blown = [d for d in deadlines if d.status in ("missed", "overdue")]
        if blown:
            titles = "; ".join(d.title for d in blown)
            e.triggers.append(Trigger(
                "missed_deadline", MUST,
                f"A statutory deadline is {blown[0].status}: {titles}.",
                _dedupe([c for d in blown for c in d.cites])))

    if settlement is not None:
        if settlement.issues:
            e.triggers.append(Trigger(
                "payout_issue", SHOULD,
                "The payout has unresolved issues: " + "; ".join(settlement.issues) + ".", []))
        if authority is not None and settlement.net_now is not None and float(settlement.net_now) > authority:
            e.triggers.append(Trigger(
                "over_authority", MUST,
                f"The amount payable now (${settlement.net_now:,}) is over the handler's "
                f"authority (${authority:,.0f}).", []))

    if exposure is not None and exposure.exposed:
        e.triggers.append(Trigger(
            "statutory_interest", MUST,
            f"${exposure.unpaid_at_deadline:,} was owed and unpaid at the 60-day limit "
            f"({exposure.deadline:%d %b %Y}); statutory interest to date is ${exposure.interest:,} plus "
            f"attorney's fees. Whether to pay it is a senior's and counsel's call.",
            list(exposure.cites)))

    if weather is not None and weather.status == "no_record" and not (walk and walk.verdict == "not_covered"):
        e.triggers.append(Trigger(
            "weather_unconfirmed", SHOULD,
            f"NOAA has no {weather.cause} report for {weather.county} County within {weather.window_days} "
            f"days of the loss; get a weather report for the address before paying.", []))

    return e


def from_workfile(wf: WorkFile, authority: float | None = None) -> Escalation:
    """Assess a finished worksheet."""
    return assess(walk=wf.walk, extraction=wf.extraction, deadlines=wf.deadlines,
                  settlement=wf.settlement, authority=authority, weather=wf.weather, exposure=wf.exposure)


def triage_lines(e: Escalation) -> list[str]:
    """Short lines for the top of the worksheet: the escalation call, if any."""
    out: list[str] = []
    for t in e.triggers:
        if t.severity == MUST:
            out.append(f"[^] ESCALATE TO A SENIOR: {t.detail}")
    for t in e.triggers:
        if t.severity == SHOULD:
            out.append(f"[>] Senior review advised: {t.detail}")
    return out


def render(e: Escalation) -> str:
    if not e.triggers:
        return "Escalation: none. Golem can stand behind this file on the facts given."
    head = {"escalate": "ESCALATE — a senior must decide this file.",
            "review": "REVIEW — a senior should look at this file."}[e.level]
    out = [head, ""]
    for t in e.triggers:
        tag = "must " if t.severity == MUST else "should"
        out.append(f"  [{tag}] {t.detail}")
        if t.clauses:
            out.append(f"         clauses: {', '.join(t.clauses)}")
    return "\n".join(out)
