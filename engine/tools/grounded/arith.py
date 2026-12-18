"""My own arithmetic for the grounded claims, written apart from golem/payout.py and golem/tppca.py
so the answer key is not a copy of the engine's output. Read straight from the TFPA form and its
endorsements:

  - Settles at actual cash value (form I.conditions.4) unless an endorsement says otherwise.
  - HO-802 / HO-804: the dwelling at replacement cost, ACV until the work is done. HO-804 keeps roof
    coverings at ACV; both keep carpeting, awnings and fences at ACV. Under 80% insurance to value,
    only limit / (80% x replacement cost) of the replacement cost is paid, and never more than that
    up front.
  - HO-803: personal property at replacement cost, ACV until replaced; at or under $1,500 of
    replacement cost, paid in full now.
  - HO-400 / HO-401 Peril 9: at most $5,000 a policy period less what the peril already paid; the
    pipe or appliance that leaked is not paid.
  - Special limits per category, the deductible once (dwelling first), each coverage capped.
  - Tex. Ins. Code ss. 542.058(a), 542.060(a): 18% a year simple interest on what was owed and
    unpaid after the 60th day from receipt of all items, until paid.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
SPECIAL = {"money": 100, "valuable_papers": 500, "jewelry_theft": 500, "business": 2500}
RC_DWELLING = {"ho-802", "ho-804"}


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def dep_of(it: dict) -> Decimal:
    dep = it.get("depreciation", 0)
    rcv = Decimal(str(it["rcv"]))
    if isinstance(dep, dict):
        return money(rcv * min(Decimal(str(dep["age"])) / Decimal(str(dep["life"])), Decimal(1)))
    return money(dep)


def deductible(pol: dict, key: str) -> Decimal:
    d = pol["deductibles"][key]
    if "percent_of_A" in d:
        return money(Decimal(str(pol["limits"]["dwelling"])) * Decimal(str(d["percent_of_A"])) / 100)
    return money(d["amount"])


def settle(pol: dict, estimate: list[dict], ded_key: str, peril9: bool = False, prior=0) -> tuple[Decimal, Decimal]:
    """(net payable now, net owed in full once the work is done)."""
    ends = set(pol.get("endorsements") or [])
    rc = {"dwelling": bool(ends & RC_DWELLING) or pol["settlement"].get("dwelling") != "acv",
          "personal_property": "ho-803" in ends or pol["settlement"].get("personal_property") != "acv"}
    items = [it for it in estimate if not (peril9 and it.get("leak_source"))]
    now: dict[str, Decimal] = {}
    full: dict[str, Decimal] = {}
    cat_now: dict[tuple[str, str], Decimal] = {}
    cat_full: dict[tuple[str, str], Decimal] = {}
    rcv_pp = sum((money(it["rcv"]) for it in items if it["coverage"] == "personal_property"), Decimal(0))
    small = "ho-803" in ends and rcv_pp <= 1500
    for it in items:
        cov = it["coverage"]
        r, dp = money(it["rcv"]), dep_of(it)
        acv = r - dp
        at_acv = (not rc[cov]) or it.get("acv_only") or (it.get("roof_covering") and "ho-804" in ends)
        if at_acv:
            n, f = acv, acv
        elif cov == "personal_property" and small:
            n, f = r, r
        else:
            n, f = acv, r
        now[cov] = now.get(cov, Decimal(0)) + n
        full[cov] = full.get(cov, Decimal(0)) + f
        if it.get("special_limit"):
            k = (cov, it["special_limit"])
            cat_now[k] = cat_now.get(k, Decimal(0)) + n
            cat_full[k] = cat_full.get(k, Decimal(0)) + f
    if "dwelling" in full and ends & RC_DWELLING and pol.get("dwelling_replacement_cost"):
        lim = Decimal(str(pol["limits"]["dwelling"]))
        need = money(Decimal(str(pol["dwelling_replacement_cost"])) * Decimal("0.8"))
        if lim < need:
            full["dwelling"] = money(full["dwelling"] * (lim / need))
            now["dwelling"] = min(now["dwelling"], full["dwelling"])
    for (cov, cat), v in cat_now.items():
        now[cov] -= max(Decimal(0), v - SPECIAL[cat])
    for (cov, cat), v in cat_full.items():
        full[cov] -= max(Decimal(0), v - SPECIAL[cat])

    def pay(basis: dict[str, Decimal]) -> dict[str, Decimal]:
        left = deductible(pol, ded_key)
        out = {}
        for cov in ("dwelling", "personal_property"):
            if cov not in basis:
                continue
            take = min(basis[cov], left)
            left -= take
            out[cov] = max(Decimal(0), min(basis[cov] - take, Decimal(str(pol["limits"][cov]))))
        return out

    p_now, p_full = pay(now), pay(full)
    if peril9:
        room = max(Decimal(0), Decimal(5000) - money(pol.get("peril_paid_this_period") or 0))
        for p in (p_now, p_full):
            over = sum(p.values(), Decimal(0)) - room
            for cov in ("personal_property", "dwelling"):
                if over > 0 and cov in p:
                    cut = min(over, p[cov])
                    p[cov] -= cut
                    over -= cut
    prior = money(prior)
    return (max(Decimal(0), money(sum(p_now.values(), Decimal(0))) - prior),
            max(Decimal(0), money(sum(p_full.values(), Decimal(0))) - prior))


def interest(all_items: str, payments: list[dict], owed, as_of: str) -> Decimal:
    """18% a year, simple, on the balance owed and unpaid after day 60, until each payment."""
    deadline = date.fromisoformat(all_items) + timedelta(days=60)
    owed = money(owed)
    pays = sorted((date.fromisoformat(p["date"]), money(p["amount"])) for p in payments)
    bal = owed - sum((a for d, a in pays if d <= deadline), Decimal(0))
    total, day = Decimal(0), deadline
    for d, a in pays:
        if d <= deadline or bal <= 0:
            continue
        total += bal * Decimal("0.18") * (d - day).days / 365
        bal, day = max(Decimal(0), bal - a), d
    end = date.fromisoformat(as_of)
    if bal > 0 and end > day:
        total += bal * Decimal("0.18") * (end - day).days / 365
    return money(total)
