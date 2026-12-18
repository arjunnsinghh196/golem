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
from golem.reason import coverage as cov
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


def extraction_to_dict(ex: Extraction) -> dict:
    return {
        "facts": [
            {"name": f.name, "value": f.value, "document": f.document, "quote": f.quote}
            for f in ex.facts.values()
        ],
        "rejected": list(ex.rejected),
        "conflicts": list(ex.conflicts),
    }


def workfile_to_dict(wf: WorkFile) -> dict:
    """The whole worksheet the UI renders for one claim."""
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
