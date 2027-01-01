"""Turn the engine's dataclasses into plain JSON-ready dicts for the workbench UI.

Nothing here computes anything: it only reshapes what the engines return. Money is kept as a
string so the exact cents survive the trip to the browser (JSON floats would not); dates become
ISO strings. The browser formats for display.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from golem import deadlines as dl
from golem import payout as po
from golem.audit import recommendation
from golem.config import get_settings
from golem.currency import convert, text_to_usd
from golem.reason import coverage as cov
from golem.reason import eligibility as el
from golem.reason.facts import Extraction
from golem.workfile import WorkFile, triage


def _money(x: Decimal | None) -> str | None:
    return None if x is None else str(x)


def _date(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _step(s: cov.Step) -> dict:
    return {
        "question": s.question,
        "answer": s.answer,
        "clause": s.clause,
        "quote": s.quote,
        "outcome": s.outcome,
    }


def walk_to_dict(w: cov.Walk) -> dict:
    return {
        "claim_id": w.claim_id,
        "form": w.form,
        "verdict": w.verdict,
        "verdict_label": cov.VERDICTS.get(w.verdict, w.verdict),
        "peril": w.peril,
        "steps": [_step(s) for s in w.steps],
        "questions": list(w.questions),
        "confirm": list(w.confirm),
        "limits": list(w.limits),
        "deductible": w.deductible,
        "settlement": w.settlement,
        "duties": [_step(d) for d in w.duties],
        "warnings": list(w.warnings),
    }


def deadline_to_dict(d: dl.Deadline) -> dict:
    return {
        "id": d.id,
        "title": d.title,
        "kind": d.kind,
        "cites": list(d.cites),
        "trigger": d.trigger,
        "trigger_label": d.trigger.replace("_", " "),
        "trigger_date": _date(d.trigger_date),
        "due": _date(d.due),
        "act_by": _date(d.act_by),
        "done_date": _date(d.done_date),
        "status": d.status,
        "urgent": d.urgent,
        "days_left": d.days_left,
        "days_to_act": d.days_to_act,
        "late_by": d.late_by,
        "adjustments": list(d.adjustments),
        "notes": list(d.notes),
    }


def _coverage_result(c: po.CoverageResult, label: str) -> dict:
    return {
        "coverage": c.coverage,
        "label": label,
        "settlement": c.settlement,
        "rcv": _money(c.rcv),
        "depreciation": _money(c.depreciation),
        "nonrecoverable": _money(c.nonrecoverable),
        "acv": _money(c.acv),
        "limit": _money(c.limit),
        "deductible_now": _money(c.deductible_now),
        "pay_now": _money(c.pay_now),
        "pay_full": _money(c.pay_full),
        "held_back": _money(c.held_back),
        "capped": c.capped,
    }


def settlement_to_dict(s: po.Settlement) -> dict:
    coverages = [
        _coverage_result(s.coverages[cov_id], s.coverage_labels.get(cov_id, cov_id))
        for cov_id in po.COVERAGES
        if cov_id in s.coverages
    ]
    return {
        "currency": s.currency,
        "deductible": _money(s.deductible),
        "deductible_note": s.deductible_note,
        "prior_payments": _money(s.prior_payments),
        "pay_now": _money(s.pay_now),
        "pay_full": _money(s.pay_full),
        "held_back": _money(s.held_back),
        "net_now": _money(s.net_now),
        "coverages": coverages,
        "steps": list(s.steps),
        "issues": list(s.issues),
    }


def escalation_to_dict(e) -> dict:
    return {
        "level": e.level,            # escalate | review | none
        "escalate": e.escalate,
        "review": e.review,
        "triggers": [
            {"code": t.code, "severity": t.severity, "detail": t.detail, "clauses": list(t.clauses)}
            for t in e.triggers
        ],
    }


def _gate_to_dict(g: el.Gate) -> dict:
    return {
        "id": g.id, "name": g.name, "status": g.status, "detail": g.detail,
        "cites": list(g.cites), "quote": g.quote, "quote_cite": g.quote_cite, "question": g.question,
    }


def _presence_to_dict(p: el.Presence | None) -> dict | None:
    if p is None:
        return None
    return {
        "period_years": p.period_years,
        "period_start": _date(p.period_start),
        "filing_date": _date(p.filing_date),
        "period_days": p.period_days,
        "required_days": p.required_days,
        "absent_days": p.absent_days,
        "present_days": p.present_days,
        "trips": [{"label": label, "absent_days": days} for label, days in p.trips],
    }


def eligibility_to_dict(e: el.Eligibility) -> dict:
    """The N-400 eligibility walk for the immigration workbench. Like the claims worksheet, every
    gate carries its own source cite (and a verbatim quote when the rulebook is fetched)."""
    return {
        "case_id": e.case_id,
        "basis": e.basis,
        "basis_label": e.basis_label,
        "verdict": e.verdict,
        "verdict_label": el.VERDICTS.get(e.verdict, e.verdict),
        "gates": [_gate_to_dict(g) for g in e.gates],
        "presence": _presence_to_dict(e.presence),
        "questions": list(e.questions),
        "escalation": escalation_to_dict(e.escalation),
        "disclaimer": e.disclaimer,
        "warnings": list(e.warnings),
    }


def case_row(e: el.Eligibility, case_id: str) -> dict:
    """A lightweight queue row for the immigration rail."""
    return {
        "id": e.case_id or case_id,
        "basis": e.basis,
        "basis_label": e.basis_label,
        "verdict": e.verdict,
        "verdict_label": el.VERDICTS.get(e.verdict, e.verdict),
        "needs_attention": e.verdict in {"fails_a_test", "need_facts", "refer"},
    }


def extraction_to_dict(ex: Extraction) -> dict:
    return {
        "facts": [
            {"name": f.name, "value": f.value, "document": f.document, "quote": f.quote}
            for f in ex.facts.values()
        ],
        "rejected": list(ex.rejected),
        "conflicts": list(ex.conflicts),
    }


# Money fields the display conversion restates; any other string carrying a ₹ amount is restated too.
MONEY_KEYS = {"rcv", "depreciation", "nonrecoverable", "acv", "limit", "deductible_now", "pay_now", "pay_full",
              "held_back", "deductible", "prior_payments", "net_now", "amount"}


def money_display(currency: str) -> dict:
    """How the workbench shows a claim's money: in its own currency, or converted to dollars at a
    stated rate (GOLEM_DISPLAY_CURRENCY, GOLEM_INR_PER_USD). The engine always computes in the
    policy's currency; only the display changes."""
    s = get_settings()
    if currency == "INR" and s.display_currency == "USD":
        return {"currency": "USD", "policy_currency": "INR", "rate": s.inr_per_usd, "rate_date": s.fx_date,
                "note": (f"Shown in US dollars at ₹{s.inr_per_usd:g} = $1 (FBIL/RBI reference rate, "
                         f"{s.fx_date}). The policy pays in rupees; each figure is converted on its own, "
                         f"so totals can differ by a cent.")}
    return {"currency": currency, "policy_currency": currency, "rate": None, "rate_date": None, "note": ""}


def to_display(obj, money: dict, key: str = ""):
    """`obj` with every amount restated per `money_display` (a no-op when nothing is converted)."""
    rate = money.get("rate")
    if not rate:
        return obj
    if isinstance(obj, dict):
        return {k: to_display(v, money, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_display(v, money, key) for v in obj]
    if isinstance(obj, str):
        if key in MONEY_KEYS:
            try:
                return str(convert(obj, rate))
            except ArithmeticError:
                return obj
        return text_to_usd(obj, rate) if "₹" in obj else obj
    return obj


def workfile_to_dict(wf: WorkFile) -> dict:
    """The whole worksheet the UI renders for one claim."""
    money = money_display(getattr(wf, "currency", "USD"))
    out = to_display(_workfile_dict(wf), money)
    out["money"] = money
    if out.get("payout"):
        out["payout"]["currency"] = money["currency"]
    return out


def _workfile_dict(wf: WorkFile) -> dict:
    return {
        "claim_id": wf.claim_id,
        "state": wf.state,
        "state_name": dl.STATE_NAMES.get(wf.state, wf.state),
        "summary": wf.summary,
        "as_of": _date(wf.as_of),
        "triage": triage(wf),
        "facts": extraction_to_dict(wf.extraction) if wf.extraction is not None else None,
        "coverage": walk_to_dict(wf.walk) if wf.walk is not None else None,
        "deadlines": [deadline_to_dict(d) for d in wf.deadlines],
        "payout": settlement_to_dict(wf.settlement) if wf.settlement is not None else None,
        "escalation": escalation_to_dict(wf.escalation) if wf.escalation is not None else None,
        "notes": list(wf.notes),
        "recommendation": recommendation(wf),
    }
