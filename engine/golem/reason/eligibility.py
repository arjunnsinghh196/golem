"""Walk a naturalization applicant through the N-400 eligibility tests, with citations and dates.

Each statutory element is a gate. Golem answers only what the law and the arithmetic settle — the
LPR period, the physical-presence day count, the continuous-residence breaks, the 90-day early-filing
window, the three-month state-residence rule, and the age-based English/civics exceptions — and
cites and quotes the primary source for each. A missing date or fact becomes a question. Anything
discretionary — good moral character, attachment to the Constitution — and the English/civics exam
itself are the human's call: they route to golem.escalate ("who decides"), never to a verdict here.

This is a TOOL for a licensed attorney or DOJ-accredited representative. Golem does not advise the
applicant, practice law, or decide eligibility; the signing representative does.

    python -m golem.reason.eligibility data/cases/naturalization/nat-5yr-clear.yaml
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import yaml

from golem.calendar import add_years, months_before, years_before
from golem.cli import cli_entry
from golem.errors import DataError
from golem.escalate import MUST, SHOULD, Escalation, Trigger
from golem.escalate import render as render_escalation
from golem.ingest import rulebook

FORM_RULES = Path(__file__).resolve().parent.parent / "rules" / "forms"
MAP_PATH = FORM_RULES / "uscis-n400.yaml"

VERDICTS = {
    "meets_tests": "Meets the statutory tests Golem can compute (human sign-off still required)",
    "fails_a_test": "Does not meet a statutory test",
    "need_facts": "Can't decide yet: dates or facts are missing",
    "refer": "Refer to the signing representative (a discretionary bar is flagged)",
}

# Gate outcomes. pass/fail/unknown mirror the coverage walk; note/review/escalate carry the
# "a human must weigh this" signal into the render and the escalation.
PASS, FAIL, UNKNOWN, NOTE, REVIEW, ESCALATE = "pass", "fail", "unknown", "note", "review", "escalate"
_MARK = {PASS: "+", FAIL: "x", UNKNOWN: "?", NOTE: " ", REVIEW: ">", ESCALATE: "^"}


@dataclass
class Trip:
    """One absence from the United States."""
    depart: date
    back: date
    purpose: str = ""

    @property
    def length_days(self) -> int:
        """Absence length for continuous residence (return minus departure)."""
        return (self.back - self.depart).days

    def absent_days(self, period_start: date, filing_date: date) -> int:
        """Days of absence for physical presence, clipped to the statutory period. The day of
        departure and the day of return both count as physical presence (12 USCIS-PM D.4(A)), so
        the fully-absent days are those strictly between them: [depart+1, back-1]. Only the part of
        that span inside the period the day count measures — [period_start, filing_date) — counts, so
        a trip that began before the period (or ends after filing) no longer gets a spurious
        present-day credit for an endpoint that falls outside the window."""
        lo = max(self.depart + timedelta(days=1), period_start)
        hi = min(self.back - timedelta(days=1), filing_date - timedelta(days=1))
        return max(0, (hi - lo).days + 1)


@dataclass
class Gate:
    id: str
    name: str
    status: str
    detail: str
    cites: list[str] = field(default_factory=list)
    quote: str = ""
    quote_cite: str = ""
    question: str = ""


@dataclass
class Presence:
    period_years: int
    period_start: date
    filing_date: date
    period_days: int
    required_days: int
    absent_days: int
    present_days: int
    trips: list[tuple[str, int]] = field(default_factory=list)   # (label, absent days)


@dataclass
class Eligibility:
    case_id: str
    basis: str
    basis_label: str
    verdict: str = ""
    gates: list[Gate] = field(default_factory=list)
    presence: Presence | None = None
    questions: list[str] = field(default_factory=list)
    escalation: Escalation = field(default_factory=Escalation)
    disclaimer: str = ""
    warnings: list[str] = field(default_factory=list)


def load_map() -> dict:
    return yaml.safe_load(MAP_PATH.read_text(encoding="utf-8"))


_ADDR_PREFIXES = ("ina-312", "ina-316", "ina-319", "8cfr-", "pm-12-", "n400-instr")


def map_clauses(m: dict) -> set[str]:
    """Every clause address the map cites, so a test can check each one exists in the sources."""
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            if node.startswith(_ADDR_PREFIXES):
                found.add(node)
        elif isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(m)
    return found


def _as_date(v: object) -> date | None:
    if isinstance(v, date):
        return v
    if isinstance(v, str) and v.strip():
        try:
            return date.fromisoformat(v.strip())
        except ValueError as ex:
            raise DataError(f"bad date {v!r}: expected an ISO date like 2026-01-31") from ex
    return None


def _years_between(start: date, end: date) -> int:
    """Whole years from start to end."""
    years = end.year - start.year - ((end.month, end.day) < (start.month, start.day))
    return years


class _Walk:
    def __init__(self, case: dict, clauses: dict[str, rulebook.Clause] | None):
        self.case = case
        self.facts = case.get("facts") or {}
        self.clauses = clauses or {}
        self.m = load_map()

    def quote(self, addr: str) -> tuple[str, str]:
        c = self.clauses.get(addr)
        return (c.quote(), c.cite) if c else ("", addr)

    def best_quote(self, addrs: list[str]) -> tuple[str, str]:
        for a in addrs:
            q, cite = self.quote(a)
            if q:
                return q, cite
        return "", (addrs[0] if addrs else "")

    def gate_from(self, gid: str) -> dict:
        return next(g for g in self.m["gates"] if g["id"] == gid)


def assess(case: dict, clauses: dict[str, rulebook.Clause] | None = None) -> Eligibility:
    w = _Walk(case, clauses)
    m = w.m
    basis = case.get("basis", "five_year")
    if basis not in m["bases"]:
        raise DataError(f"unknown basis {basis!r}; known: {', '.join(m['bases'])}")
    base = m["bases"][basis]
    e = Eligibility(case.get("id", ""), basis, base["label"], disclaimer=m["disclaimer"])
    if clauses is None:
        e.warnings.append("Sources not on this machine, so no quotes. "
                          "Run: python -m golem.ingest.rulebook fetch-all")

    filing = _as_date(case.get("filing_date"))
    if filing is None:
        e.verdict = "need_facts"
        e.questions.append("What is the intended filing date for Form N-400?")
        e.gates.append(Gate("filing_date", "Filing date", UNKNOWN,
                            "No filing date given; every period is measured against it."))
        return e

    f = w.facts
    lpr_since = _as_date(f.get("lpr_since"))
    birth = _as_date(f.get("birth_date"))
    state_since = _as_date(f.get("state_residence_since"))
    n470 = bool(f.get("n470_approved"))
    years = base["years"]

    trips: list[Trip] = []
    for t in f.get("trips") or []:
        dep, ret = _as_date(t.get("depart")), _as_date(t.get("return"))
        if dep and ret:
            trips.append(Trip(dep, ret, str(t.get("purpose", ""))))

    _gate_lpr(w, e, lpr_since, filing)
    _gate_physical_presence(w, e, basis, base, filing, trips)
    _gate_continuous_residence(w, e, filing, trips, n470)
    _gate_early_filing(w, e, years, lpr_since, filing)
    _gate_state_residence(w, e, state_since, filing)
    _gate_english(w, e, birth, lpr_since, filing)
    _gate_civics(w, e, birth, lpr_since, filing)
    _gate_gmc(w, e)
    _gate_attachment(w, e, basis)

    _verdict(e)
    return e


# --- gates ---------------------------------------------------------------------------------------

def _gate_lpr(w: _Walk, e: Eligibility, lpr_since: date | None, filing: date) -> None:
    g = w.gate_from("lpr")
    q, cite = w.best_quote(g["cites"])
    if lpr_since is None:
        qn = "On what date did the applicant become an LPR (the green-card 'Resident Since' date)?"
        e.gates.append(Gate("lpr", g["name"], UNKNOWN,
                            "When did the applicant become a lawful permanent resident?",
                            g["cites"], q, cite, question=qn))
        e.questions.append(qn)
        return
    if lpr_since > filing:
        e.gates.append(Gate("lpr", g["name"], FAIL,
                            f"The LPR date ({lpr_since}) is after the filing date ({filing}).",
                            g["cites"], q, cite))
        return
    yrs = _years_between(lpr_since, filing)
    e.gates.append(Gate("lpr", g["name"], PASS,
                        f"A lawful permanent resident since {lpr_since} ({yrs} years at filing).",
                        g["cites"], q, cite))


def _gate_physical_presence(w: _Walk, e: Eligibility, basis: str, base: dict, filing: date,
                            trips: list[Trip]) -> None:
    g = w.gate_from("physical_presence")
    required = base["physical_presence_days"]
    period_start = years_before(filing, base["years"])
    period_days = (filing - period_start).days
    pres = Presence(base["years"], period_start, filing, period_days, required, 0, period_days)
    for t in trips:
        a = t.absent_days(period_start, filing)
        if a:
            pres.trips.append((f"{t.depart}->{t.back}" + (f" ({t.purpose})" if t.purpose else ""), a))
        pres.absent_days += a
    pres.present_days = period_days - pres.absent_days
    e.presence = pres
    q, cite = w.best_quote(g["cites"])
    detail = (f"{pres.present_days} days present of {required} required "
              f"({period_days}-day period from {period_start}, {pres.absent_days} days absent).")
    status = PASS if pres.present_days >= required else FAIL
    if status == FAIL:
        detail += f" Short by {required - pres.present_days} day(s)."
    e.gates.append(Gate("physical_presence", g["name"], status, detail, g["cites"], q, cite))


def _gate_continuous_residence(w: _Walk, e: Eligibility, filing: date, trips: list[Trip],
                               n470: bool) -> None:
    g = w.gate_from("continuous_residence")
    cr = w.m["rules"]["continuous_residence"]
    pmin, hard = cr["presumption_break_min_days"], cr["hard_break_min_days"]
    ordered = sorted(trips, key=lambda x: x.length_days, reverse=True)
    hard_trips = [t for t in ordered if t.length_days >= hard]
    pres_trips = [t for t in ordered if pmin <= t.length_days < hard]

    def span(t: Trip) -> str:
        return f"{t.length_days}-day ({t.depart}->{t.back})"

    status = PASS
    details: list[str] = []
    cites = list(g["cites"])
    quote_addrs = g["cites"]

    if hard_trips:
        cites = cr["one_year_or_more"]["cites"] + cr["n470"]["cites"]
        quote_addrs = cr["one_year_or_more"]["cites"]
        listed = "; ".join(span(t) for t in hard_trips)
        if n470:
            status = REVIEW
            details.append(f"Absence(s) of one year or more: {listed}. Form N-470 is claimed as "
                           "preserving residence — verify the N-470 approval covers each.")
            e.escalation.triggers.append(Trigger(
                "continuous_residence_n470", SHOULD,
                "An absence of a year or more is claimed preserved by Form N-470; verify the approval.",
                cites))
        else:
            status = FAIL
            details.append(f"Absence(s) of one year or more break continuous residence (no Form N-470): "
                           f"{listed}. A new period runs from each return.")
            e.escalation.triggers.append(Trigger(
                "continuous_residence_break", MUST,
                "An absence of a year or more breaks continuous residence; whether Form N-470 or a "
                "new accrued period applies is the representative's call.", cites))
            e.questions.append("Was Form N-470 approved to preserve residence for the year-plus absence?")

    if pres_trips:
        if status == PASS:
            status = REVIEW
            cites = cr["six_to_twelve_months"]["cites"]
            quote_addrs = cr["six_to_twelve_months"]["cites"]
        listed = "; ".join(span(t) for t in pres_trips)
        details.append(f"Absence(s) of more than six months but less than a year raise a rebuttable "
                       f"presumption that continuous residence broke: {listed}.")
        for t in pres_trips:
            e.escalation.triggers.append(Trigger(
                "continuous_residence_presumption", SHOULD,
                f"A {t.length_days}-day absence raises a rebuttable presumption the continuous residence "
                "broke; the applicant must overcome it with ties to the U.S.",
                cr["six_to_twelve_months"]["cites"]))
            e.questions.append(
                f"Can the applicant rebut the presumption that residence broke during the {t.length_days}-day "
                "absence (kept a job, home, family and tax ties in the U.S.)?")

    detail = " ".join(details) or "No single absence long enough to break continuity on the dates given."
    q, cite = w.best_quote(quote_addrs)
    e.gates.append(Gate("continuous_residence", g["name"], status, detail, cites, q, cite))


def _gate_early_filing(w: _Walk, e: Eligibility, years: int, lpr_since: date | None,
                       filing: date) -> None:
    g = w.gate_from("early_filing")
    rule = w.m["rules"]["early_filing"]
    q, cite = w.best_quote(g["cites"])
    if lpr_since is None:
        e.gates.append(Gate("early_filing", g["name"], UNKNOWN,
                            "Needs the LPR date to find the earliest filing date.", g["cites"], q, cite))
        return
    completion = add_years(lpr_since, years)
    earliest = completion - timedelta(days=rule["days_before"])
    if filing >= completion:
        detail = (f"Filed on/after completing {years} years as an LPR ({completion}); "
                  "the 90-day rule is not even needed.")
        status = PASS
    elif filing >= earliest:
        days_early = (completion - filing).days
        detail = (f"Within the 90-day early-filing window (earliest {earliest}; completes {completion}; "
                  f"{days_early} days early). Every other requirement must still be met at filing.")
        status = PASS
    else:
        detail = (f"Filed too early: earliest is {earliest} (90 days before the {completion} completion of "
                  f"{years} years as an LPR).")
        status = FAIL
    e.gates.append(Gate("early_filing", g["name"], status, detail, g["cites"], q, cite))


def _gate_state_residence(w: _Walk, e: Eligibility, state_since: date | None, filing: date) -> None:
    g = w.gate_from("state_residence")
    rule = w.m["rules"]["state_residence"]
    q, cite = w.best_quote(g["cites"])
    if state_since is None:
        qn = "Since when has the applicant lived in the state or USCIS district where they will file?"
        e.gates.append(Gate("state_residence", g["name"], UNKNOWN,
                            "Needs the date the applicant began residing in the filing state/district.",
                            g["cites"], q, cite, question=qn))
        e.questions.append(qn)
        return
    cutoff = months_before(filing, rule["months"])
    if state_since <= cutoff:
        status, detail = PASS, (f"In the state/district since {state_since}, at least {rule['months']} "
                                f"months before filing (cutoff {cutoff}).")
    else:
        status, detail = FAIL, (f"Only in the state/district since {state_since}; needs to be on or before "
                                f"{cutoff} ({rule['months']} months before filing).")
    e.gates.append(Gate("state_residence", g["name"], status, detail, g["cites"], q, cite))


def _gate_english(w: _Walk, e: Eligibility, birth: date | None, lpr_since: date | None,
                  filing: date) -> None:
    g = w.gate_from("english")
    if birth is None or lpr_since is None:
        q, cite = w.best_quote(g["cites"])
        e.gates.append(Gate("english", g["name"], NOTE,
                            "English exam applies unless an age exception is met (needs birth and LPR dates "
                            "to check).", g["cites"], q, cite))
        return
    age = _years_between(birth, filing)
    lpr_years = _years_between(lpr_since, filing)
    for exc in g.get("exceptions", []):
        if age >= exc["min_age"] and lpr_years >= exc["min_lpr_years"]:
            q, cite = w.best_quote(exc["cites"])
            e.gates.append(Gate("english", g["name"], NOTE,
                                f"Exempt from English ({exc['id'].replace('_', '/')}): age {age}, "
                                f"{lpr_years} years as an LPR. {exc['why']} "
                                "(Approximation: 'living in the U.S.' is taken as time since LPR.)",
                                exc["cites"], q, cite))
            return
    q, cite = w.best_quote(g["cites"])
    e.gates.append(Gate("english", g["name"], NOTE,
                        f"English exam required (age {age}, {lpr_years} years as an LPR: no age exception). "
                        "USCIS administers the exam; Golem does not score it.", g["cites"], q, cite))


def _gate_civics(w: _Walk, e: Eligibility, birth: date | None, lpr_since: date | None,
                 filing: date) -> None:
    g = w.gate_from("civics")
    q, cite = w.best_quote(g["cites"])
    detail = "Civics test on U.S. history and government, administered by USCIS. Golem does not score it."
    cites = list(g["cites"])
    sc = g.get("special_consideration")
    if sc and birth and lpr_since:
        if _years_between(birth, filing) >= sc["min_age"] and _years_between(lpr_since, filing) >= sc["min_lpr_years"]:
            detail += f" {sc['why']}"
            cites += sc["cites"]
            q, cite = w.best_quote(sc["cites"])
    e.gates.append(Gate("civics", g["name"], NOTE, detail, cites, q, cite))


def _gate_gmc(w: _Walk, e: Eligibility) -> None:
    g = w.gate_from("good_moral_character")
    q, cite = w.best_quote(g["cites"])
    issues = [str(i) for i in (w.facts.get("gmc_issues") or [])]
    if issues:
        detail = ("Possible good-moral-character issue(s) in the file: " + "; ".join(issues) +
                  ". Good moral character (INA 101(f)) is a discretionary determination — a licensed "
                  "representative must weigh the record before filing.")
        e.gates.append(Gate("good_moral_character", g["name"], ESCALATE, detail, g["cites"], q, cite))
        e.escalation.triggers.append(Trigger("good_moral_character", MUST, detail, g["cites"]))
    else:
        detail = ("Good moral character over the statutory period is a discretionary determination for the "
                  "signing representative; no automatic statutory bar is flagged in the file.")
        e.gates.append(Gate("good_moral_character", g["name"], REVIEW, detail, g["cites"], q, cite))
        e.escalation.triggers.append(Trigger("good_moral_character_review", SHOULD, detail, g["cites"]))


def _gate_attachment(w: _Walk, e: Eligibility, basis: str) -> None:
    g = w.gate_from("attachment_and_oath")
    q, cite = w.best_quote(g["cites"])
    detail = ("Attachment to the principles of the Constitution and willingness to take the Oath of "
              "Allegiance are determinations for the representative and the USCIS officer, not Golem.")
    if basis == "three_year":
        detail += (" For the 3-year spouse basis, also verify three years of marital union with a U.S.-"
                   "citizen spouse (INA 319(a)).")
    e.gates.append(Gate("attachment_and_oath", g["name"], REVIEW, detail, g["cites"], q, cite))
    e.escalation.triggers.append(Trigger("attachment_and_oath", SHOULD, detail, g["cites"]))


def _verdict(e: Eligibility) -> None:
    e.questions = list(dict.fromkeys(e.questions))
    if any(g.status == FAIL for g in e.gates):
        e.verdict = "fails_a_test"
    elif any(g.status == UNKNOWN for g in e.gates) or e.questions:
        e.verdict = "need_facts"
    elif e.escalation.escalate:
        e.verdict = "refer"
    else:
        e.verdict = "meets_tests"


# --- rendering & IO ------------------------------------------------------------------------------

def render(e: Eligibility) -> str:
    out = [f"Case {e.case_id or '(unnamed)'} | N-400 eligibility walk", f"Basis: {e.basis_label}", "",
           f"Verdict: {VERDICTS[e.verdict]}", ""]
    for g in e.gates:
        out.append(f" [{_MARK[g.status]}] {g.name}")
        out.append(f"     {g.detail}" + (f"  [{g.quote_cite}]" if g.quote_cite and g.quote else ""))
        if g.quote:
            out.append(f'     "{g.quote}"')
    if e.presence:
        p = e.presence
        out += ["", f"Physical presence ({p.period_years}-year period {p.period_start} -> {p.filing_date}):",
                f"  period {p.period_days} days  - absent {p.absent_days} days  = present {p.present_days} days "
                f"(need {p.required_days})"]
        for label, days in p.trips:
            out.append(f"    absent {days:>4} day(s): {label}")
    if e.questions:
        out += ["", "Ask before deciding:"] + [f"  - {q}" for q in e.questions]
    out += ["", render_escalation(e.escalation)]
    if e.warnings:
        out += [""] + [f"Note: {x}" for x in e.warnings]
    out += ["", e.disclaimer]
    return "\n".join(out)


def assess_file(path: str | Path) -> Eligibility:
    case = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(case, dict):
        raise DataError(f"{path}: expected a case mapping")
    return assess(case, rulebook.load_all())


@cli_entry
def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    print(render(assess_file(argv[0])))   # cli_entry's utf8_console() makes the console UTF-8 for quotes
    return 0


if __name__ == "__main__":
    sys.exit(main())
