"""Independent arithmetic for the Indian claims: written from the Bharat Griha Raksha wording and
the IRDAI circular, not from golem/payout.py or golem/irdai.py, so that agreement means something.
Rupees, two decimals, half up."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

P = Decimal("0.01")

# RBI Bank Rate (= MSF rate), with the date each took effect.
BANK_RATE = [(date(2023, 2, 8), Decimal("6.75")), (date(2025, 2, 7), Decimal("6.50")),
             (date(2025, 4, 9), Decimal("6.25")), (date(2025, 6, 6), Decimal("5.75")),
             (date(2025, 12, 5), Decimal("5.50"))]


def r(x) -> Decimal:
    return Decimal(str(x)).quantize(P, rounding=ROUND_HALF_UP)


def settle(policy: dict, estimate: list[dict]) -> Decimal:
    """What BGR pays: repair or replacement cost, no depreciation, no deductible; fees and debris
    capped at 5% and 2% of the rest of the building claim; valuables at their agreed value (0
    without the optional cover); F.5 and F.6 property at nothing; each cover capped at its sum
    insured; contents built in at 20% of the building sum insured (at most Rs 10 lakh)."""
    limits = dict(policy["limits"])
    if "personal_property" not in limits and "dwelling" in limits:
        limits["personal_property"] = min(r(Decimal(limits["dwelling"]) * Decimal("0.2")), Decimal(1000000))
    agreed = policy.get("special_limits", {})
    total = Decimal(0)
    for cov in ("dwelling", "personal_property", "loss_of_use"):
        lines = [e for e in estimate if e["coverage"] == cov]
        if not lines:
            continue
        base = sum((Decimal(str(e["rcv"])) for e in lines if not e.get("special_limit")), Decimal(0))
        cat: dict[str, Decimal] = {}
        for e in lines:
            if e.get("special_limit"):
                cat[e["special_limit"]] = cat.get(e["special_limit"], Decimal(0)) + Decimal(str(e["rcv"]))
        paid = base
        for k, amt in cat.items():
            cap = {"professional_fees": base * Decimal("0.05"), "debris_removal": base * Decimal("0.02")}.get(
                k, Decimal(str(agreed.get(k, 0))))
            paid += min(amt, r(cap))
        total += min(paid, Decimal(str(limits[cov])))
    return r(total)


def bank_rate(d: date) -> Decimal:
    return [rate for start, rate in BANK_RATE if start <= d][-1]


def interest(notice: date, paid: date, owed) -> Decimal:
    """Bank Rate + 2% a year, simple, day by day from intimation to payment."""
    total, d = Decimal(0), notice
    while d < paid:
        total += Decimal(str(owed)) * (bank_rate(d) + 2) / 100 / 365
        d += timedelta(days=1)
    return r(total)


def survey_penalty(appointed: date, report: date) -> Decimal:
    return Decimal(500) * max(0, (report - appointed).days - 15)


def award_penalty(award: date, paid: date) -> Decimal:
    return Decimal(5000) * max(0, (paid - award).days - 30)
