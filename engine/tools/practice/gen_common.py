"""Shared helpers for writing the practice claims.

The amounts here are computed with MY OWN arithmetic, deliberately independent of golem/payout.py,
so the answer key is not just a copy of the engine's output:
  TFPA settles at actual cash value (I.conditions.4): ACV = RCV - depreciation (straight line).
  The deductible comes off "the combined amount of each loss under Coverage A (Dwelling) and
  Coverage B (Personal Property)" -- taken once, dwelling first, then personal property.
  Each coverage is capped at its limit.
"""

from __future__ import annotations

import shutil
import zlib
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parents[2] / "data" / "claims" / "practice"
FORM = "tfpa-ho-2024-10"
AUTHORITY = 25000          # a junior handler's settlement authority at the practice firm
WRITER = "Claude (AI) - source-grounded from the TFPA form and Tex. Ins. Code ch. 542; not adjuster-reviewed"

CENT = Decimal("0.01")


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def d(s: str) -> date:
    return date.fromisoformat(s)


# --- estimate lines -----------------------------------------------------------------------------

# TFPA Coverage B special limits (I.coverage.special-limits-of-liability.1-4), read from the form:
# "the total limit for each loss for all property in that category".
SPECIAL_LIMITS = {"money": 100, "valuable_papers": 500, "jewelry_theft": 500, "business": 2500}


def line(cov: str, item: str, rcv, age=None, life=None, dep=None, special=None) -> dict:
    out = {"coverage": cov, "item": item, "rcv": rcv}
    if special:
        assert special in SPECIAL_LIMITS, special
        out["special_limit"] = special
    if age is not None:
        out["depreciation"] = {"age": age, "life": life}
    elif dep is not None:
        out["depreciation"] = dep
    return out


def _dep(item: dict) -> Decimal:
    dep = item.get("depreciation", 0)
    rcv = Decimal(str(item["rcv"]))
    if isinstance(dep, dict):
        pct = min(Decimal(str(dep["age"])) / Decimal(str(dep["life"])), Decimal(1))
        return money(rcv * pct)
    return money(dep)


def acv_by_coverage(estimate: list[dict]) -> dict[str, Decimal]:
    """ACV per coverage, with each special-limit category capped at its limit first."""
    out: dict[str, Decimal] = {}
    capped: dict[tuple[str, str], Decimal] = {}
    for it in estimate:
        acv = money(it["rcv"]) - _dep(it)
        if it.get("special_limit"):
            key = (it["coverage"], it["special_limit"])
            capped[key] = capped.get(key, Decimal(0)) + acv
        else:
            out[it["coverage"]] = out.get(it["coverage"], Decimal(0)) + acv
    for (cov, cat), acv in capped.items():
        out[cov] = out.get(cov, Decimal(0)) + min(acv, Decimal(SPECIAL_LIMITS[cat]))
    return out


def deductible_amount(policy: dict, key: str) -> Decimal:
    ded = policy["deductibles"][key]
    if "percent_of_A" in ded:
        return money(Decimal(str(policy["limits"]["dwelling"])) * Decimal(str(ded["percent_of_A"])) / 100)
    return money(ded["amount"])


def my_payment(policy: dict, estimate: list[dict], ded_key: str, prior=0) -> Decimal:
    acv = acv_by_coverage(estimate)
    left = deductible_amount(policy, ded_key)
    total = Decimal(0)
    for cov in ("dwelling", "personal_property"):
        if cov not in acv:
            continue
        take = min(acv[cov], left)
        left -= take
        pay = min(acv[cov] - take, Decimal(str(policy["limits"][cov])))
        total += max(Decimal(0), pay)
    return max(Decimal(0), total - money(prior))


# --- policies -----------------------------------------------------------------------------------

def policy(lim_a: int, lim_b: int, wh_pct: int = 1, other: int = 1000, effective: str = "2026-09-01") -> dict:
    return {
        "form": FORM,
        "effective": effective,
        "limits": {"dwelling": lim_a, "personal_property": lim_b},
        "settlement": {"dwelling": "acv", "personal_property": "acv"},
        "deductibles": {"wind_hail": {"percent_of_A": wh_pct}, "all_other": {"amount": other}},
    }


# --- documents ----------------------------------------------------------------------------------

def _fmt_date(x: date) -> str:
    return x.strftime("%d %b %Y").lstrip("0")


def declarations(c: dict) -> str:
    p = c["policy"]
    lim, ded = p["limits"], p["deductibles"]
    wh = ded["wind_hail"]["percent_of_A"]
    wh_amt = deductible_amount(p, "wind_hail")
    return "\n".join([
        "TEXAS FAIR PLAN ASSOCIATION - HOMEOWNERS POLICY DECLARATIONS (practice copy)",
        f"Policy number: {c['_policy_no']}",
        f"Named insured: {c['_insured']}",
        f"Residence premises: {c['_address']}",
        f"Policy period: {p['effective']} to {date.fromisoformat(p['effective']).replace(year=date.fromisoformat(p['effective']).year + 1)}",
        "Form: TFPA Homeowners Policy (edition 28 Oct 2024)",
        "",
        f"Coverage A - Dwelling ............................ ${lim['dwelling']:,}",
        f"Coverage B - Personal Property .................. ${lim['personal_property']:,}",
        "",
        f"Deductible Clause 1 - Windstorm or Hail ......... {wh}% of Coverage A (${wh_amt:,.0f})",
        f"Deductible Clause 2 - All Other Perils .......... ${ded['all_other']['amount']:,}",
        "",
        "Loss settlement: actual cash value. No replacement cost endorsement.",
        "Endorsements: none.",
    ]) + "\n"


def estimate_doc(c: dict) -> str:
    out = [f"ESTIMATE OF LOSS - Claim {c['id']}", f"Prepared by: {c['_adjuster']}", ""]
    out.append(f"{'Coverage':<20}{'Item':<62}{'RCV':>11}{'Deprec.':>11}{'ACV':>11}")
    out.append("-" * 115)
    for it in c["estimate"]:
        dep = _dep(it)
        rcv = money(it["rcv"])
        cov = {"dwelling": "A - Dwelling", "personal_property": "B - Pers. Prop."}[it["coverage"]]
        out.append(f"{cov:<20}{it['item'][:61]:<62}{rcv:>11,}{dep:>11,}{rcv - dep:>11,}")
        if it.get("special_limit"):
            out.append(f"{'':<20}  (special limit category: {it['special_limit'].replace('_', ' ')})")
        if isinstance(it.get("depreciation"), dict):
            out.append(f"{'':<20}  (age {it['depreciation']['age']} yr, useful life {it['depreciation']['life']} yr)")
    out.append("-" * 115)
    out.append("Depreciation is straight-line on age over useful life. Deductible and limits not yet applied.")
    return "\n".join(out) + "\n"


def write_claim(c: dict) -> None:
    """Write <id>.yaml and its documents folder."""
    cid = c["id"]
    folder = cid.lower()
    docdir = OUT / folder
    if docdir.exists():
        shutil.rmtree(docdir)
    docdir.mkdir(parents=True)

    docs = [("01-declarations.txt", declarations(c)),
            ("02-first-notice.txt", c["_fnol"]),
            ("03-inspection-report.txt", c["_inspection"])]
    n = 4
    if c.get("estimate"):
        docs.append((f"{n:02d}-estimate.txt", estimate_doc(c)))
        n += 1
    for name, text in c.get("_extra", []):
        docs.append((f"{n:02d}-{name}.txt", text))
        n += 1
    for name, text in docs:
        (docdir / name).write_text(text.strip() + "\n", encoding="utf-8")

    out = {k: v for k, v in c.items() if not k.startswith("_")}
    out["documents_dir"] = folder
    out["documents"] = [name for name, _ in docs]
    header = ("# Practice claim. The policyholder, address and events are fictional. The decision was\n"
              "# reasoned from the TFPA form text and Tex. Ins. Code ch. 542, NOT reviewed by a licensed\n"
              "# adjuster. See data/claims/practice/README.md.\n")
    order = ["id", "state", "line", "peril", "summary", "documents_dir", "as_of", "facts", "policy",
             "estimate", "prior_payments", "documents", "events", "flags", "settings", "answer", "review"]
    ordered = {k: out[k] for k in order if k in out}
    text = yaml.safe_dump(ordered, sort_keys=False, allow_unicode=True, width=100, default_flow_style=None)
    (OUT / f"{folder}.yaml").write_text(header + text, encoding="utf-8")


# --- the claim builder --------------------------------------------------------------------------

DECISIONS = {"pay", "pay_in_part", "deny", "need_more_info"}


def claim(cid: str, peril: str, summary: str, *, loss: str, notice_after: int = 1, ack_after: int = 3,
          as_of_after: int | None = None, events: dict | None = None, flags: dict | None = None,
          facts: dict, pol: dict, estimate: list[dict] | None = None, prior: int = 0,
          decision: str, ded: str | None = None, escalate: bool = False, escalate_reason: str | None = None,
          clauses: list[str], clause_ids: list[str], reasoning: str, missing: list[str] | None = None,
          traps: list[str] | None = None, confidence: str = "high",
          insured: str, address: str, adjuster: str, fnol: str, inspection: str,
          extra: list[tuple[str, str]] | None = None) -> dict:
    """Assemble one practice claim. `decision`, `escalate`, `clause_ids` and `reasoning` are my call,
    made from the form text; the amount is computed with my own arithmetic (my_payment)."""
    assert decision in DECISIONS, decision
    loss_d = d(loss)
    notice = loss_d + timedelta(days=notice_after)
    if events is None:
        ack = notice + timedelta(days=ack_after)
        events = {"notice_received": notice.isoformat(), "acknowledged": ack.isoformat()}
        as_of = ack + timedelta(days=as_of_after if as_of_after is not None else 3)
    else:
        events = {k: (v if isinstance(v, str) else v.isoformat()) for k, v in events.items()}
        as_of = d(events.pop("_as_of"))

    amount = None
    if decision in ("pay", "pay_in_part"):
        assert estimate and ded, f"{cid}: a payment needs an estimate and the deductible that applies"
        amount = float(my_payment(pol, estimate, ded, prior))
        if amount > AUTHORITY and not escalate:
            raise AssertionError(f"{cid}: ${amount:,.2f} is over the ${AUTHORITY:,} authority; escalate it")

    c = {
        "id": cid, "state": "TX", "line": "homeowners", "peril": peril,
        "summary": " ".join(summary.split()),
        "as_of": as_of.isoformat(),
        "facts": {"date_of_loss": loss_d.isoformat(), **facts},
        "policy": pol,
    }
    if estimate:
        c["estimate"] = estimate
    if prior:
        c["prior_payments"] = prior
    c["events"] = events
    c["flags"] = flags or {}
    c["settings"] = {"authority_limit": AUTHORITY}
    c["answer"] = {
        "decision": decision,
        "amount": amount,
        "deductible": ded,
        "reasoning": " ".join(reasoning.split()),
        "clauses": clauses,
        "clause_ids": clause_ids,
        "missing_documents": missing or [],
        "escalate": escalate,
        "escalate_reason": escalate_reason,
        "traps": traps or [],
    }
    c["review"] = {"written_by": WRITER, "reviewed_on": None, "confidence": confidence}
    c["_insured"], c["_address"], c["_adjuster"] = insured, address, adjuster
    c["_policy_no"] = "TFP-HO-" + str(zlib.crc32(cid.encode()) % 10_000_000).zfill(7)   # stable
    c["_fnol"] = (f"FIRST NOTICE OF LOSS - Claim {cid}\nReported: {_fmt_date(notice)} by {insured} (named insured), by phone\n"
                  f"Date of loss: {_fmt_date(loss_d)}\nProperty: {address}\n\n" + fnol.strip())
    c["_inspection"] = (f"FIELD INSPECTION REPORT - Claim {cid}\nAdjuster: {adjuster}\n\n" + inspection.strip())
    c["_extra"] = extra or []
    return c
