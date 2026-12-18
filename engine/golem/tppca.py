"""Texas prompt-payment exposure: statutory interest on what was owed but not paid in time.

Tex. Ins. Code s. 542.058(a): an insurer that delays paying a claim for more than 60 days after it
receives all the items it reasonably asked for owes damages under s. 542.060: interest on the
amount of the claim at 18% a year, plus attorney's fees. (In an action under ch. 542A, the rate is
the judgment rate plus 5%: s. 542.060(c).)

What the Texas Supreme Court has said, which this follows:
  - Paying an appraisal award does not end the exposure (Barbara Technologies Corp. v. State Farm
    Lloyds, 589 S.W.3d 806 (Tex. 2019); Ortiz v. State Farm Lloyds, 589 S.W.3d 127 (Tex. 2019)).
  - A timely partial payment does not stop interest on the part that was owed but not paid by the
    deadline (Hinojos v. State Farm Lloyds, 619 S.W.3d 651 (Tex. 2021)).
  - The same reasoning was applied to a Texas FAIR Plan hail claim, where paying the award plus
    estimated interest did not end the claim as a matter of law (Texas FAIR Plan Ass'n v. Ahmed,
    No. 14-20-00585-CV (Tex. App.—Houston [14th Dist.] 2022)).

So the exposure is computed on the amount ultimately owed (an appraisal award less the
deductible, say): simple interest at 18% a year on the unpaid balance, from the day after the
60-day deadline until each payment brings it down. Whether a timely payment was "reasonable"
enough to avoid liability is unsettled after Hinojos: that, and fees, are a senior's and
counsel's call. This only does the arithmetic, with the authority for each step.

Claim fields used:
    events.all_items_received   the date the 60 days run from
    payments: [{date, amount, what}]
    owed: the amount ultimately owed under the policy (e.g. award less deductible), or
    appraisal: {award_date, award_amount} with the deductible taken from the policy
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

CENT = Decimal("0.01")
RATE = Decimal("0.18")
DAYS = 60
STATUTE = "Tex. Ins. Code s. 542.058(a)"
DAMAGES = "Tex. Ins. Code s. 542.060(a)"
CASES = {
    "barbara": "Barbara Technologies Corp. v. State Farm Lloyds, 589 S.W.3d 806 (Tex. 2019)",
    "hinojos": "Hinojos v. State Farm Lloyds, 619 S.W.3d 651 (Tex. 2021)",
    "ahmed": "Texas FAIR Plan Ass'n v. Ahmed, No. 14-20-00585-CV (Tex. App.—Houston [14th Dist.] 2022)",
}


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def _d(v) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v))


@dataclass
class Exposure:
    owed: Decimal
    deadline: date
    paid_by_deadline: Decimal
    unpaid_at_deadline: Decimal
    interest: Decimal
    through: date
    still_unpaid: Decimal
    steps: list[str] = field(default_factory=list)
    cites: list[str] = field(default_factory=list)

    @property
    def exposed(self) -> bool:
        return self.unpaid_at_deadline > 0


def compute(all_items_received, payments: list[dict], owed, as_of=None) -> Exposure:
    """Interest at 18% a year on what was owed and unpaid after the 60-day deadline."""
    start = _d(all_items_received)
    deadline = start + timedelta(days=DAYS)
    owed = money(owed)
    pays = sorted(((_d(p["date"]), money(p["amount"]), str(p.get("what", "payment"))) for p in payments),
                  key=lambda x: x[0])
    as_of = _d(as_of) if as_of else max([deadline] + [p[0] for p in pays])
    paid_by = sum((a for d, a, _ in pays if d <= deadline), Decimal(0))
    unpaid = max(Decimal(0), owed - paid_by)
    steps = [f"All requested items received {start:%d %b %Y}; the 60-day limit ends {deadline:%d %b %Y} ({STATUTE}).",
             f"Owed under the policy: ${owed:,}. Paid by the deadline: ${paid_by:,}. "
             f"Unpaid at the deadline: ${unpaid:,}."]
    cites = [STATUTE]
    interest = Decimal(0)
    balance = unpaid
    day = deadline
    for d, amt, what in pays:
        if d <= deadline or balance <= 0:
            continue
        days = (d - day).days
        part = balance * RATE * days / 365
        interest += part
        steps.append(f"${balance:,} unpaid for {days} days to {d:%d %b %Y} at 18% a year = ${money(part):,}; "
                     f"then ${amt:,} paid ({what}).")
        balance = max(Decimal(0), balance - amt)
        day = d
    if balance > 0 and as_of > day:
        days = (as_of - day).days
        part = balance * RATE * days / 365
        interest += part
        steps.append(f"${balance:,} still unpaid for {days} days to {as_of:%d %b %Y} at 18% a year = ${money(part):,}.")
    interest = money(interest)
    if unpaid > 0:
        cites.append(DAMAGES)
        steps.append(f"Statutory interest to date: ${interest:,}, plus reasonable attorney's fees ({DAMAGES}).")
        if any(d > deadline for d, _, _ in pays):
            steps.append(f"Paying the later amount (an appraisal award, say) does not end this exposure "
                         f"({CASES['barbara']}; {CASES['ahmed']}).")
            cites += [CASES["barbara"], CASES["ahmed"]]
        if paid_by > 0:
            steps.append(f"The timely payment of ${paid_by:,} doesn't stop interest on the ${unpaid:,} that was "
                         f"owed and unpaid ({CASES['hinojos']}). Whether it was close enough to what was owed "
                         f"to be 'reasonable' is unsettled: a senior and counsel decide.")
            cites.append(CASES["hinojos"])
    else:
        steps.append("Everything owed was paid within 60 days: no statutory interest.")
    return Exposure(owed, deadline, money(paid_by), money(unpaid), interest, as_of, money(balance), steps, cites)


def owed_for_claim(claim: dict, deductible: Decimal | None = None) -> Decimal | None:
    if claim.get("owed") is not None:
        return money(claim["owed"])
    ap = claim.get("appraisal") or {}
    if ap.get("award_amount") is None:
        return None
    if deductible is None:
        ded = ((claim.get("policy") or {}).get("deductible") or {}).get("amount")
        deductible = money(ded) if ded is not None else Decimal(0)
    return max(Decimal(0), money(ap["award_amount"]) - deductible)


def for_claim(claim: dict, as_of=None, deductible: Decimal | None = None) -> Exposure | None:
    """The exposure for a Texas claim that has the dates and amounts, else None."""
    if str(claim.get("state", "")).upper() != "TX":
        return None
    start = (claim.get("events") or {}).get("all_items_received")
    owed = owed_for_claim(claim, deductible)
    if not start or owed is None:
        return None
    return compute(start, claim.get("payments") or [], owed, as_of)


def summary(e: Exposure) -> str:
    return (f"${e.unpaid_at_deadline:,} was owed and unpaid at the 60-day limit ({e.deadline:%d %b %Y}); "
            f"statutory interest to date is ${e.interest:,} plus attorney's fees. Whether to pay it is a "
            f"senior's and counsel's call.")


def render(e: Exposure) -> str:
    out = ["Texas prompt-payment exposure:"] + [f"  {s}" for s in e.steps]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) not in (1, 2):
        print(__doc__)
        return 2
    claim = yaml.safe_load(Path(argv[0]).read_text(encoding="utf-8"))
    e = for_claim(claim, argv[1] if len(argv) == 2 else None)
    print(render(e) if e else "Not a Texas claim with events.all_items_received and an amount owed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
