"""What a late Indian home claim costs: IRDAI's interest and per-day penalties.

The IRDAI Master Circular on Protection of Policyholders' Interests, 2024 (Part C) attaches money
to three delays on a retail general insurance claim:

  interest   A claim not settled within the timelines carries interest at the RBI Bank Rate plus
             2%, from the date of intimation to the date of payment, paid without being asked
             (V.3.ii). The timeline is 7 days from the survey report, or from the 15th day after
             the surveyor was appointed, whichever is earlier (V.4.5); it does not apply to
             property insured on a reinstatement value basis.
  survey     A survey report later than 15 days after the surveyor's appointment costs Rs 500 a
             day, paid to the claimant (V.4.4).
  ombudsman  An Ombudsman award not paid within 30 days costs Rs 5,000 a day (VI.4.ii), unless the
             insurer appealed within 30 days.

Interest uses the Bank Rate in force on each day (golem/rules/in.yaml, from RBI policy
statements). Whether it is owed is the insurer's call to confirm; this only does the arithmetic
and cites each step.

    python -m golem.irdai data/claims/india/in-flood-101.yaml --as-of 2024-03-01
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

import yaml

from golem import deadlines as dl
from golem.currency import localize
from golem.payout import money


@dataclass
class Item:
    code: str                 # interest | survey_delay | ombudsman_delay
    amount: Decimal
    cites: list[str]
    steps: list[str] = field(default_factory=list)


@dataclass
class Exposure:
    items: list[Item] = field(default_factory=list)
    owed: Decimal | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def total(self) -> Decimal:
        return sum((i.amount for i in self.items), Decimal(0))

    @property
    def exposed(self) -> bool:
        return self.total > 0

    @property
    def cites(self) -> list[str]:
        return list(dict.fromkeys(c for i in self.items for c in i.cites))

    def summary(self) -> str:
        parts = {"interest": "interest at bank rate plus 2%", "survey_delay": "the late survey report",
                 "ombudsman_delay": "the unpaid Ombudsman award"}
        what = "; ".join(f"${i.amount:,} for {parts.get(i.code, i.code)}" for i in self.items if i.amount)
        return localize(f"IRDAI delay money owed to the policyholder to date: {what}. A senior confirms "
                        f"and pays it with the claim, without waiting to be asked.", "INR")


def _rules() -> dict:
    return dl.load_rules("IN")


def bank_rate_on(d: date, table: list[dict] | None = None) -> Decimal:
    table = table if table is not None else _rules()["bank_rate"]
    rate = None
    for row in sorted(table, key=lambda r: r["from"]):
        start = row["from"] if isinstance(row["from"], date) else date.fromisoformat(str(row["from"]))
        if start <= d:
            rate = Decimal(str(row["percent"]))
    if rate is None:
        raise ValueError(f"no Bank Rate on record for {d}; add it to golem/rules/in.yaml")
    return rate


def interest(start: date, end: date, owed: Decimal, payments: list[tuple[date, Decimal]] | None = None,
             over: Decimal = Decimal(2), table: list[dict] | None = None) -> tuple[Decimal, list[str]]:
    """Simple interest at (Bank Rate + over)% a year on the balance, day by day from `start` to `end`.
    Each payment lowers the balance from its date. Returns the amount and one line per stretch."""
    pays = sorted(payments or [])
    balance, total, steps = money(owed), Decimal(0), []
    d = start
    while d < end and balance > 0:
        rate = bank_rate_on(d, table) + over
        stop = end
        nxt_pay = next((p for p in pays if p[0] > d), None)
        if nxt_pay and nxt_pay[0] < stop:
            stop = nxt_pay[0]
        for row in sorted(table if table is not None else _rules()["bank_rate"], key=lambda r: str(r["from"])):
            f = row["from"] if isinstance(row["from"], date) else date.fromisoformat(str(row["from"]))
            if d < f < stop:
                stop = f
                break
        days = (stop - d).days
        amt = balance * rate / 100 * days / 365
        total += amt
        steps.append(f"${balance:,} x {rate}% x {days} days / 365 ({d:%d %b %Y} to {stop:%d %b %Y}) = ${money(amt):,}")
        for p in pays:
            if p[0] == stop:
                balance = max(Decimal(0), balance - money(p[1]))
        d = stop
    return money(total), steps


def _date(v) -> date | None:
    if v is None or isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


def for_claim(claim: dict, as_of: date, settlement=None, deadlines: list | None = None) -> Exposure | None:
    """The IRDAI delay money on an Indian claim, or None for any other jurisdiction."""
    if str(claim.get("state", "")).upper() != "IN":
        return None
    r = _rules()
    pen = r["penalties"]
    ev = {k: _date(v) for k, v in (claim.get("events") or {}).items()}
    flags = claim.get("flags") or {}
    e = Exposure()

    # Interest at bank rate plus 2%, when the settlement timeline was missed.
    owed = claim.get("owed")
    if owed is None and settlement is not None:
        owed = settlement.pay_full
    e.owed = money(owed) if owed is not None else None
    dlx = next((d for d in deadlines or [] if d.id == "in.interest"), None)
    late = dlx is not None and dlx.status in ("overdue", "missed")
    notice = ev.get("notice_received")
    if late and dlx is not None and dlx.due is not None and notice and e.owed:
        pays: list[tuple[date, Decimal]] = [(date.fromisoformat(str(p["date"])), money(p["amount"]))
                                            for p in claim.get("payments") or []]
        paid = ev.get("paid")
        if not pays and paid:
            pays = [(paid, e.owed)]
        end = min(as_of, max(p[0] for p in pays)) if pays else as_of
        amt, steps = interest(notice, end, e.owed, pays, Decimal(str(pen["interest_over_bank_rate"]["percent"])))
        paid_to = f"not yet paid; to {as_of:%d %b %Y}" if not pays else f"{end:%d %b %Y}"
        head = (f"Not settled by {dlx.due:%d %b %Y}, the end of the IRDAI timeline, so interest at the RBI "
                f"Bank Rate plus 2% runs from intimation ({notice:%d %b %Y}) to payment ({paid_to}).")
        cites = list(dict.fromkeys([pen["interest_over_bank_rate"]["cite"], *dlx.cites]))
        e.items.append(Item("interest", amt, cites, [head] + steps))
    elif dlx is not None and dlx.status == "not_applicable" and flags.get("reinstatement_basis"):
        e.notes.append("Reinstatement-value building cover: the 7-day decision timeline, and so the interest "
                       "that follows it, does not apply (Part C, V.4.5). Settle as soon as the repair bills are in.")

    # Rs 500 a day for a survey report later than 15 days.
    appointed, report = ev.get("surveyor_appointed"), ev.get("survey_report_received")
    if appointed and not flags.get("no_survey"):
        upto = report or as_of
        days_late = (upto - appointed).days - 15
        if days_late > 0:
            per = money(pen["survey_report_per_day"]["amount"])
            got = f"received {report:%d %b %Y}" if report else f"still not in on {as_of:%d %b %Y}"
            e.items.append(Item("survey_delay", money(per * days_late), [pen["survey_report_per_day"]["cite"]], [
                f"Surveyor appointed {appointed:%d %b %Y}; report {got}: {days_late} day(s) past the 15-day "
                f"limit x ${per:,} = ${money(per * days_late):,}, payable to the claimant."]))

    # Rs 5,000 a day for an Ombudsman award unpaid after 30 days.
    award = ev.get("award_received")
    if award and not flags.get("award_appealed"):
        upto = ev.get("award_paid") or as_of
        days_late = (upto - award).days - 30
        if days_late > 0:
            per = money(pen["ombudsman_award_per_day"]["amount"])
            e.items.append(Item("ombudsman_delay", money(per * days_late), [pen["ombudsman_award_per_day"]["cite"]], [
                f"Award received {award:%d %b %Y}; {days_late} day(s) past the 30 days to pay x ${per:,} "
                f"= ${money(per * days_late):,}, on top of penal interest under the Ombudsman Rules."]))

    # The surveyor rule: over Rs 1 lakh needs a licensed surveyor.
    over = money(pen["survey_required_over"]["amount"])
    if settlement is not None and settlement.pay_full > over and flags.get("no_survey"):
        e.notes.append(f"The loss is over $1,00,000.00, so it must be surveyed by a licensed surveyor and loss "
                       f"assessor ({pen['survey_required_over']['cite']}); the file says no survey.")
    return e


def render(e: Exposure) -> str:
    out = ["IRDAI delay exposure:"]
    if not e.items:
        out.append("  None: the timelines that carry money have been met so far.")
    for i in e.items:
        out += [f"  {s}" for s in i.steps]
        out.append(f"  = ${i.amount:,} ({'; '.join(i.cites)})")
    out += [f"  Note: {n}" for n in e.notes]
    if e.items:
        out.append(f"  Total to date: ${e.total:,}.")
    return localize("\n".join(out), "INR")


def main(argv: list[str] | None = None) -> int:
    from golem.cli import utf8_console  # noqa: PLC0415
    from golem.payout import settle_claim  # noqa: PLC0415
    utf8_console()
    p = argparse.ArgumentParser(description="IRDAI interest and penalties on a late Indian claim.")
    p.add_argument("claim")
    p.add_argument("--as-of", default=None)
    a = p.parse_args(argv)
    claim = yaml.safe_load(open(a.claim, encoding="utf-8"))
    as_of = date.fromisoformat(a.as_of) if a.as_of else date.today()
    _, s = settle_claim(claim) if claim.get("estimate") else (None, None)
    dls = dl.compute(dl.Claim.from_dict(claim), as_of)
    e = for_claim(claim, as_of, s, dls)
    print(render(e) if e else "Not an Indian claim.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

