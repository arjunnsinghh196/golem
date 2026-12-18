"""Homeowners claim payout maths: replacement cost, depreciation, actual cash value,
deductible, limits and holdback.

All money is Decimal, rounded to the cent (half up). Nothing here is left to a model.

The calculation, per occurrence:
1. Per coverage (A dwelling, B other structures, C personal property, D loss of use,
   LO law and ordinance), add up the estimate: replacement cost (RCV), depreciation, and
   actual cash value (ACV = RCV - depreciation).
2. Decide what is owed now and what is owed once repairs or replacement are done, from the
   policy's settlement basis for that coverage:
     acv             pay ACV; nothing more later
     rc_holdback     pay ACV now; release recoverable depreciation as work is done
     rc_no_holdback  pay replacement cost now (less non-recoverable depreciation)
3. Take the deductible once per occurrence, coverage by coverage in the policy's order.
4. Cap each coverage at its limit.

Run on a claim file with policy and estimate sections:
    python -m golem.payout data/claims/examples/tx-water-001.yaml
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

from golem import endorsements as endorse
from golem.cli import utf8_console
from golem.currency import localize

CENT = Decimal("0.01")
COVERAGES = ("A", "B", "C", "D", "LO")
COVERAGE_NAMES = {
    "A": "Coverage A (dwelling)",
    "B": "Coverage B (other structures)",
    "C": "Coverage C (personal property)",
    "D": "Coverage D (loss of use)",
    "LO": "Law and ordinance",
}
ALIASES = {"dwelling": "A", "other_structures": "B", "personal_property": "C", "loss_of_use": "D",
           "law_and_ordinance": "LO"}
SETTLEMENTS = ("acv", "rc_holdback", "rc_no_holdback")

FORM_RULES = Path(__file__).resolve().parent / "rules" / "forms"
# Estimate-line flags the payout understands: roof_covering and acv_only lines stay at actual cash
# value under an endorsement that says so; a leak_source line (the pipe or appliance that leaked)
# is not paid when the peril says so.
ITEM_TAGS = ("roof_covering", "acv_only", "leak_source")


def _form_coverage_labels(form_id: str) -> dict[str, str]:
    """A form may relabel coverages for display: the TFPA form, for one, calls personal
    property 'Coverage B', not the ISO 'Coverage C' this module uses internally. Returns
    ISO-letter -> the form's label; empty if the form is unknown or renames nothing. The
    maths never changes, only the names shown to the adjuster."""
    path = FORM_RULES / f"{form_id}.yaml"
    if not path.exists():
        return {}
    m = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    raw = m.get("coverage_labels") or {}
    return {ALIASES.get(k, k): str(v) for k, v in raw.items()}


@dataclass(frozen=True)
class SpecialLimit:
    """A per-loss cap on one category of property, from the form: a fixed amount (e.g. $500 for theft
    of jewelry; 0 for property the form doesn't cover) or a share of the rest of the claim (e.g.
    architects' fees up to 5% of the claim amount). It caps the category's total; it never raises
    the coverage limit."""
    amount: Decimal | None
    clause: str
    what: str
    percent_of_claim: Decimal | None = None

    def cap(self, rest_of_claim: Decimal) -> Decimal:
        if self.percent_of_claim is not None:
            return money(rest_of_claim * self.percent_of_claim / 100)
        return self.amount if self.amount is not None else Decimal(0)

    def describe(self) -> str:
        if self.percent_of_claim is not None:
            return f"{self.percent_of_claim:g}% of the rest of the claim"
        return f"${self.amount:,} per loss"


def _form_map(form_id: str) -> dict:
    path = FORM_RULES / f"{form_id}.yaml"
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def _form_special_limits(form_id: str) -> dict[str, SpecialLimit]:
    path = FORM_RULES / f"{form_id}.yaml"
    if not path.exists():
        return {}
    m = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out = {}
    for k, v in (m.get("special_limits") or {}).items():
        pct = v.get("percent_of_claim")
        out[k] = SpecialLimit(money(v["amount"]) if v.get("amount") is not None else None,
                              str(v["clause"]), " ".join(str(v.get("what", k)).split()),
                              Decimal(str(pct)) if pct is not None else None)
    return out


FL_INITIAL_PAYMENT = "Fla. Stat. s. 627.7011(3)(a)"
FL_CONTENTS = "Fla. Stat. s. 627.7011(3)(b)"
FL_LAW_ORDINANCE = "Fla. Stat. s. 627.7011(2)"


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def straight_line_depreciation(rcv, age_years, life_years, max_percent=None) -> Decimal:
    """Depreciation = RCV x age / useful life, optionally capped at a percentage of RCV."""
    rcv, age, life = Decimal(str(rcv)), Decimal(str(age_years)), Decimal(str(life_years))
    if life <= 0:
        raise ValueError("useful life must be positive")
    pct = min(age / life, Decimal(1))
    if max_percent is not None:
        pct = min(pct, Decimal(str(max_percent)) / 100)
    return money(rcv * pct)


# ---------------------------------------------------------------------------
# Inputs


@dataclass
class LineItem:
    coverage: str
    description: str
    rcv: Decimal
    depreciation: Decimal = Decimal(0)
    recoverable: bool = True  # can the depreciation be recovered once work is done?
    special_limit: str = ""   # a special-limit category the form caps per loss (e.g. jewelry_theft)
    tags: frozenset[str] = frozenset()   # see ITEM_TAGS

    @classmethod
    def from_dict(cls, d: dict) -> LineItem:
        cov = ALIASES.get(d["coverage"], d["coverage"])
        if cov not in COVERAGES:
            raise ValueError(f"unknown coverage {d['coverage']!r}")
        dep = d.get("depreciation", 0)
        if isinstance(dep, dict):  # {age: 10, life: 20, max_percent: 50}
            dep = straight_line_depreciation(d["rcv"], dep["age"], dep["life"], dep.get("max_percent"))
        item = cls(cov, str(d.get("item", "")), money(d["rcv"]), money(dep), bool(d.get("recoverable", True)),
                   str(d.get("special_limit") or ""), frozenset(t for t in ITEM_TAGS if d.get(t)))
        if item.depreciation > item.rcv:
            raise ValueError(f"depreciation is more than the replacement cost: {item.description}")
        return item


@dataclass
class Policy:
    limits: dict[str, Decimal]
    settlement: dict[str, str]
    deductible: Decimal
    deductible_note: str
    deductible_order: tuple[str, ...] = ("A", "B", "C")
    deductible_before_limit: bool = True
    coverage_labels: dict[str, str] = field(default_factory=lambda: dict(COVERAGE_NAMES))
    special_limits: dict[str, SpecialLimit] = field(default_factory=dict)
    endorsements: tuple[str, ...] = ()
    acv_items: dict | None = None            # lines an endorsement keeps at ACV, and its clause
    insurance_to_value: dict | None = None   # {percent, clause}: the 80% rule
    small_loss: dict | None = None           # {amount, clause, coverage}: pay RC now at or under it
    dwelling_replacement_cost: Decimal | None = None
    peril_paid_this_period: Decimal = Decimal(0)
    notes: list[tuple[str, str]] = field(default_factory=list)   # (coverage, text)
    issues: list[str] = field(default_factory=list)
    currency: str = "USD"

    @classmethod
    def from_dict(cls, d: dict) -> Policy:
        limits = {ALIASES.get(k, k): money(v) for k, v in (d.get("limits") or {}).items() if v is not None}
        settlement = {ALIASES.get(k, k): v for k, v in (d.get("settlement") or {}).items()}
        for cov, basis in settlement.items():
            if basis not in SETTLEMENTS:
                raise ValueError(f"unknown settlement basis {basis!r} for {cov}")

        ded = d.get("deductible") or {}
        if "percent_of_A" in ded:
            if "A" not in limits:
                raise ValueError("a percentage deductible needs a Coverage A limit")
            pct = Decimal(str(ded["percent_of_A"]))
            amount = money(limits["A"] * pct / 100)
            note = f"{pct}% of the Coverage A limit (${limits['A']:,}) = ${amount:,}"
        else:
            amount = money(ded.get("amount", 0))
            note = f"${amount:,}"

        # Law and ordinance limit as a percentage of Coverage A (Florida defaults to 25%).
        lo_pct = d.get("law_and_ordinance_percent")
        if lo_pct is not None and "A" in limits:
            limits["LO"] = money(limits["A"] * Decimal(str(lo_pct)) / 100)

        # Display labels: ISO names, then the form's own renames, then any inline override.
        labels = dict(COVERAGE_NAMES)
        if d.get("form"):
            labels.update(_form_coverage_labels(d["form"]))
        labels.update({ALIASES.get(k, k): str(v) for k, v in (d.get("coverage_labels") or {}).items()})
        for k in labels:
            if k not in COVERAGES:
                raise ValueError(f"coverage_labels names an unknown coverage {k!r}")

        # Endorsements: replacement cost, and the lines that stay at ACV. The endorsement is the
        # contract, so it wins over a settlement typed into the claim; a mismatch is flagged.
        form = d.get("form")
        ends = tuple(str(e).lower() for e in d.get("endorsements") or ())
        notes: list[tuple[str, str]] = []
        issues: list[str] = []
        end_s = endorse.settlement(ends, form) if (ends and form) else None
        if end_s:
            for key, basis in end_s["basis"].items():
                cov = ALIASES[key]
                if cov in settlement and settlement[cov] != basis:
                    issues.append(f"The claim says {settlement[cov]} for {labels[cov]}, but the endorsement "
                                  f"({end_s['clauses'][key]}) settles it at {basis}; the endorsement is used.")
                settlement[cov] = basis
                clause, days = end_s["holdback"].get(key, (end_s["clauses"][key], None))
                notes.append((cov, f"{labels[cov]} settles at replacement cost under {end_s['clauses'][key]}"
                              + (f"; actual cash value until the work is done, which must be within {days} "
                                 f"days of the loss ({clause})." if days else ".")))
        if form:
            fm = _form_map(form)
            if (fm.get("settlement") or {}).get("basis") == "acv":
                granted = {ALIASES[k] for k in (end_s or {}).get("basis", {})}
                for cov, basis in settlement.items():
                    if basis != "acv" and cov not in granted and cov in ("A", "B", "C"):
                        issues.append(f"The form settles {labels[cov]} at actual cash value "
                                      f"({fm['settlement']['clause']}) and no replacement-cost endorsement "
                                      f"is listed, but the claim says {basis}. Check the declarations page.")
        rc_dw = d.get("dwelling_replacement_cost")

        fm = _form_map(form) if form else {}
        if amount == 0 and "deductibles" in fm and not fm["deductibles"]:
            note = "None: the form has no deductible."
        # A cover the form builds in when none is declared (BGR: contents at 20% of the building
        # sum insured, at most Rs 10 lakh, when both are insured).
        for key, rule in (fm.get("default_limits") or {}).items():
            cov, base = ALIASES.get(key, key), ALIASES.get(rule["percent_of"], rule["percent_of"])
            if cov not in limits and base in limits:
                amt = money(limits[base] * Decimal(str(rule["percent"])) / 100)
                if rule.get("max") is not None:
                    amt = min(amt, money(rule["max"]))
                limits[cov] = amt
                notes.append((cov, f"No {labels[cov]} sum insured declared: the built-in cover is "
                                   f"{rule['percent']}% of the {labels[base]} sum insured"
                                   + (f", at most ${money(rule['max']):,}" if rule.get("max") is not None else "")
                                   + f", so ${amt:,} ({rule['clause']})."))
        special = _form_special_limits(form) if form else {}
        # The schedule can set a category's amount (the agreed value of an optional cover).
        for cat, amt in (d.get("special_limits") or {}).items():
            if cat not in special:
                raise ValueError(f"policy.special_limits names {cat!r}, which the form doesn't list")
            sp = special[cat]
            special[cat] = SpecialLimit(money(amt), sp.clause, sp.what, None)

        return cls(
            limits=limits,
            settlement=settlement,
            deductible=amount,
            deductible_note=note,
            deductible_order=tuple(ALIASES.get(c, c) for c in d.get("deductible_applies_to", ("A", "B", "C"))),
            deductible_before_limit=bool(d.get("deductible_before_limit", True)),
            coverage_labels=labels,
            special_limits=special,
            endorsements=ends,
            acv_items=(end_s or {}).get("acv_items"),
            insurance_to_value=(end_s or {}).get("insurance_to_value"),
            small_loss=(end_s or {}).get("small_loss"),
            dwelling_replacement_cost=money(rc_dw) if rc_dw is not None else None,
            peril_paid_this_period=money(d.get("peril_paid_this_period") or 0),
            notes=notes,
            issues=issues,
            currency=str(fm.get("currency") or d.get("currency") or "USD"),
        )


# ---------------------------------------------------------------------------
# Output


@dataclass
class CoverageResult:
    coverage: str
    settlement: str
    rcv: Decimal = Decimal(0)
    depreciation: Decimal = Decimal(0)
    nonrecoverable: Decimal = Decimal(0)
    acv: Decimal = Decimal(0)
    limit: Decimal | None = None
    deductible_now: Decimal = Decimal(0)
    deductible_full: Decimal = Decimal(0)
    pay_now: Decimal = Decimal(0)
    pay_full: Decimal = Decimal(0)
    capped: bool = False

    @property
    def held_back(self) -> Decimal:
        return self.pay_full - self.pay_now


@dataclass
class Settlement:
    coverages: dict[str, CoverageResult]
    deductible: Decimal
    deductible_note: str
    prior_payments: Decimal
    steps: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    coverage_labels: dict[str, str] = field(default_factory=lambda: dict(COVERAGE_NAMES))
    currency: str = "USD"

    @property
    def pay_now(self) -> Decimal:
        return sum((c.pay_now for c in self.coverages.values()), Decimal(0))

    @property
    def pay_full(self) -> Decimal:
        return sum((c.pay_full for c in self.coverages.values()), Decimal(0))

    @property
    def held_back(self) -> Decimal:
        return self.pay_full - self.pay_now

    @property
    def net_now(self) -> Decimal:
        return max(Decimal(0), self.pay_now - self.prior_payments)


# ---------------------------------------------------------------------------
# The calculation


def _bases(settlement: str, rcv: Decimal, depreciation: Decimal, nonrecoverable: Decimal) -> tuple[Decimal, Decimal]:
    """What is owed now and in full, before deductible and limit, for one settlement basis."""
    acv, rc_net = rcv - depreciation, rcv - nonrecoverable   # rc_net: never-paid depreciation out
    if settlement == "acv":
        return acv, acv
    if settlement == "rc_holdback":
        return acv, rc_net
    return rc_net, rc_net   # rc_no_holdback


def _apply_deductible(bases: dict[str, Decimal], deductible: Decimal, order) -> dict[str, Decimal]:
    """Take the deductible once, coverage by coverage in `order`. Returns the amount taken from each."""
    left = deductible
    taken = {c: Decimal(0) for c in bases}
    for c in order:
        if c in bases and left > 0:
            t = min(bases[c], left)
            taken[c] = t
            left -= t
    return taken


def _item_basis(policy: Policy, it: LineItem, coverage_basis: str) -> str:
    """The settlement basis for one line: an endorsement can keep some lines at ACV (roof coverings
    under HO-804; carpeting, awnings and fences under HO-802)."""
    if coverage_basis == "acv" or not policy.acv_items:
        return coverage_basis
    if "acv_only" in it.tags or ("roof_covering" in it.tags and "roof" in policy.acv_items.get("what", "")):
        return "acv"
    return coverage_basis


def settle(
    policy: Policy,
    items: list[LineItem],
    state: str | None = None,
    total_loss_dwelling: bool = False,
    prior_payments=0,
    peril_rules: dict | None = None,
) -> Settlement:
    state = (state or "").upper()
    peril_rules = peril_rules or {}
    res: dict[str, CoverageResult] = {}
    steps: list[str] = [text for cov, text in policy.notes if any(it.coverage == cov for it in items)]
    special_steps: list[tuple[str, str]] = []
    issues: list[str] = list(policy.issues)

    # Lines the peril doesn't pay (the pipe or appliance that leaked, under HO-400).
    item_rules = peril_rules.get("item_rules") or {}
    paid_items: list[LineItem] = []
    for it in items:
        rule = next((item_rules[t] for t in it.tags if t in item_rules), None)
        if rule:
            special_steps.append((it.coverage, f"Not paid: {it.description} (${it.rcv:,}), {rule['why']} "
                                               f"({rule['clause']})."))
            res.setdefault(it.coverage, CoverageResult(it.coverage, policy.settlement.get(it.coverage, "acv")))
            continue
        paid_items.append(it)
    items = paid_items

    for it in items:
        c = res.setdefault(it.coverage, CoverageResult(it.coverage, policy.settlement.get(it.coverage, "acv")))
        c.rcv += it.rcv
        c.depreciation += it.depreciation
        if not it.recoverable:
            c.nonrecoverable += it.depreciation
    for c in res.values():
        c.acv = c.rcv - c.depreciation
        c.limit = policy.limits.get(c.coverage)
        if c.coverage not in policy.settlement:
            issues.append(f"No settlement basis given for {policy.coverage_labels[c.coverage]}; "
                          f"treated as actual cash value.")
        if c.limit is None:
            issues.append(f"No limit given for {policy.coverage_labels[c.coverage]}; not capped.")

    # Florida: a total loss of the dwelling is paid at replacement cost with no holdback.
    if state == "FL" and total_loss_dwelling and "A" in res and res["A"].settlement == "rc_holdback":
        res["A"].settlement = "rc_no_holdback"
        steps.append(f"Total loss of the dwelling in Florida: replacement cost is paid with "
                     f"no holdback ({FL_INITIAL_PAYMENT}).")

    # Small personal property losses under a replacement-cost endorsement are paid in full now.
    sl = policy.small_loss
    if sl:
        cov = ALIASES.get(sl["coverage"], sl["coverage"])
        if cov in res and res[cov].settlement == "rc_holdback" and res[cov].rcv <= money(sl["amount"]):
            res[cov].settlement = "rc_no_holdback"
            steps.append(f"{policy.coverage_labels[cov]}: replacement cost ${res[cov].rcv:,} is not more than "
                         f"${money(sl['amount']):,}, so replacement cost is paid now ({sl['clause']}).")

    # What is owed now and in full, line by line (a line may stay at ACV under an endorsement).
    now_basis: dict[str, Decimal] = {cov: Decimal(0) for cov in res}
    full_basis: dict[str, Decimal] = {cov: Decimal(0) for cov in res}
    acv_lines: dict[str, Decimal] = {}
    for it in items:
        kind = _item_basis(policy, it, res[it.coverage].settlement)
        if kind != res[it.coverage].settlement:
            acv_lines[it.coverage] = acv_lines.get(it.coverage, Decimal(0)) + it.rcv
        n, f = _bases(kind, it.rcv, it.depreciation, it.depreciation if not it.recoverable else Decimal(0))
        now_basis[it.coverage] += n
        full_basis[it.coverage] += f
    ai = policy.acv_items or {}
    for cov, amt in acv_lines.items():
        special_steps.append((cov, f"${amt:,} of the estimate ({ai.get('what')}) stays at actual "
                                   f"cash value ({ai.get('clause')})."))

    # The 80% rule: a dwelling insured for less than 80% of its replacement cost gets only a share
    # of the replacement cost. ACV is still paid up front, but never more than that share.
    itv = policy.insurance_to_value
    if itv and "A" in res and res["A"].settlement != "acv":
        lim = policy.limits.get("A")
        rc_dw = policy.dwelling_replacement_cost
        if rc_dw is None or lim is None:
            issues.append(f"The dwelling's full replacement cost (and the Coverage A limit) is needed to check "
                          f"the {itv['percent']}% insurance-to-value rule ({itv['clause']}).")
        else:
            need = money(rc_dw * Decimal(itv["percent"]) / 100)
            if lim < need:
                share = lim / need
                before = full_basis["A"]
                full_basis["A"] = money(before * share)
                now_basis["A"] = min(now_basis["A"], full_basis["A"])
                special_steps.append(("A",
                    f"Insured for ${lim:,}, less than {itv['percent']}% of the ${rc_dw:,} replacement cost "
                    f"(${need:,}): only {lim:,}/{need:,} of the replacement cost is paid, ${full_basis['A']:,} "
                    f"of ${before:,} ({itv['clause']})."))
            else:
                special_steps.append(("A", f"Insured for ${lim:,}, at least {itv['percent']}% of the ${rc_dw:,} "
                                           f"replacement cost, so replacement cost is paid in full ({itv['clause']})."))

    # Special limits: a category of property (jewelry stolen, cash, business property) is capped at
    # the form's per-loss amount before the deductible. The excess comes off that coverage's basis.
    groups: dict[tuple[str, str], list[LineItem]] = {}
    for it in items:
        if it.special_limit:
            if it.special_limit not in policy.special_limits:
                raise ValueError(f"{it.description!r} names the special limit {it.special_limit!r}, "
                                 f"which the policy form doesn't list")
            groups.setdefault((it.coverage, it.special_limit), []).append(it)
    # A share-of-claim cap is measured against the coverage's lines that carry no special limit.
    rest_now: dict[str, Decimal] = {c: Decimal(0) for c in res}
    rest_full: dict[str, Decimal] = {c: Decimal(0) for c in res}
    for it in items:
        if not it.special_limit:
            n, f = _bases(_item_basis(policy, it, res[it.coverage].settlement), it.rcv, it.depreciation,
                          it.depreciation if not it.recoverable else Decimal(0))
            rest_now[it.coverage] += n
            rest_full[it.coverage] += f
    for (cov, cat), group in groups.items():
        spl = policy.special_limits[cat]
        kind = res[cov].settlement
        now_cat = full_cat = Decimal(0)
        for it in group:
            n, f = _bases(kind, it.rcv, it.depreciation, it.depreciation if not it.recoverable else Decimal(0))
            now_cat += n
            full_cat += f
        cap_now, cap_full = spl.cap(rest_now[cov]), spl.cap(rest_full[cov])
        over_now, over_full = max(Decimal(0), now_cat - cap_now), max(Decimal(0), full_cat - cap_full)
        now_basis[cov] -= over_now
        full_basis[cov] -= over_full
        if over_now or over_full:
            if spl.percent_of_claim is not None:
                cap_text = f"{spl.percent_of_claim:g}% of the ${rest_full[cov]:,} claim, ${cap_full:,}"
            elif not cap_full:
                cap_text = "nothing: not covered"
            else:
                cap_text = f"${cap_full:,} per loss"
            special_steps.append((cov,
                f"Limit on {spl.what}: ${max(now_cat, full_cat):,} claimed, capped at {cap_text} "
                f"({spl.clause}); ${max(over_now, over_full):,} is not paid."))

    ded_now = _apply_deductible(now_basis, policy.deductible, policy.deductible_order)
    ded_full = _apply_deductible(full_basis, policy.deductible, policy.deductible_order)

    for cov in COVERAGES:
        if cov not in res:
            continue
        c = res[cov]
        c.deductible_now, c.deductible_full = money(ded_now[cov]), money(ded_full[cov])
        for when, basis, ded in (("now", now_basis[cov], ded_now[cov]), ("full", full_basis[cov], ded_full[cov])):
            if c.limit is None:
                pay = basis - ded
            elif policy.deductible_before_limit:
                pay = min(basis - ded, c.limit)
            else:
                pay = min(basis, c.limit) - ded
            pay = max(Decimal(0), pay)
            if c.limit is not None and basis - ded > c.limit:
                c.capped = True
            setattr(c, f"pay_{when}", money(pay))

    # A peril with its own cap for the policy period (HO-400 Peril 9: $5,000), less what it has
    # already paid this period. The excess comes off personal property first, then the dwelling.
    agg = peril_rules.get("aggregate_limit")
    agg_step = ""
    if agg:
        room = max(Decimal(0), money(agg["amount"]) - policy.peril_paid_this_period)
        for when in ("now", "full"):
            total = sum((getattr(c, f"pay_{when}") for c in res.values()), Decimal(0))
            over = max(Decimal(0), total - room)
            if when == "full" and over:
                agg_step = (f"This peril pays at most ${money(agg['amount']):,} a policy period ({agg['clause']})"
                            + (f", less ${policy.peril_paid_this_period:,} already paid for it" if
                               policy.peril_paid_this_period else "")
                            + f": ${total:,} is owed before the cap, so ${over:,} is not paid.")
            for cov in reversed(COVERAGES):
                if over <= 0:
                    break
                if cov in res:
                    c = res[cov]
                    cut = min(over, getattr(c, f"pay_{when}"))
                    setattr(c, f"pay_{when}", money(getattr(c, f"pay_{when}") - cut))
                    over -= cut

    for cov in COVERAGES:
        if cov not in res:
            continue
        c = res[cov]
        name = policy.coverage_labels[cov]
        if c.depreciation:
            steps.append(f"{name}: replacement cost ${c.rcv:,} less depreciation ${c.depreciation:,} "
                         f"= actual cash value ${c.acv:,}.")
        else:
            steps.append(f"{name}: repair or replacement cost ${c.rcv:,}, with no depreciation.")
        if c.nonrecoverable:
            steps.append(f"  ${c.nonrecoverable:,} of the depreciation is non-recoverable and is never paid.")
        steps += [f"  {text}" for where, text in special_steps if where == cov]
        if c.deductible_now:
            steps.append(f"  Deductible taken here: ${c.deductible_now:,}.")
        if c.capped:
            steps.append(f"  Capped at the ${c.limit:,} limit.")
        if c.settlement == "rc_holdback":
            steps.append(
                f"  Settles at replacement cost with holdback: pay ${c.pay_now:,} now; "
                f"${c.held_back:,} more as repairs or replacement are completed."
            )
        elif c.settlement == "rc_no_holdback":
            steps.append(f"  Settles at replacement cost with no holdback: pay ${c.pay_now:,} now.")
        else:
            steps.append(f"  Settles at actual cash value: pay ${c.pay_now:,}.")
    if agg_step:
        steps.append(agg_step)

    unused = policy.deductible - sum(ded_now.values(), Decimal(0))
    if unused > 0:
        steps.append(f"The covered loss is less than the deductible by ${unused:,}, so that part is not paid.")

    # Florida checks
    if state == "FL":
        if "C" in res and res["C"].settlement == "rc_holdback":
            steps.append(
                f"Personal property at replacement cost with holdback is allowed in Florida only under the "
                f"receipts process the policyholder was told about before binding ({FL_CONTENTS}2.)."
            )

    cur = policy.currency
    s = Settlement(res, policy.deductible, localize(policy.deductible_note, cur), money(prior_payments),
                   [localize(x, cur) for x in steps], [localize(x, cur) for x in issues],
                   coverage_labels=policy.coverage_labels, currency=cur)
    return s


def check_initial_payment(s: Settlement, proposed, state: str) -> list[str]:
    """Florida: on a replacement-cost dwelling claim, the first payment must be at least ACV less deductible."""
    if state.upper() != "FL" or "A" not in s.coverages:
        return []
    a = s.coverages["A"]
    if a.settlement == "acv":
        return []
    minimum = money(max(Decimal(0), a.acv - a.deductible_now))
    if a.limit is not None:
        minimum = min(minimum, a.limit)
    proposed = money(proposed)
    if proposed < minimum:
        return [
            f"The proposed first dwelling payment of ${proposed:,} is below the ${minimum:,} minimum "
            f"(actual cash value less deductible) required by {FL_INITIAL_PAYMENT}."
        ]
    return []


# ---------------------------------------------------------------------------
# Command line


def choose_deductible(policy: dict, key: str | None) -> dict:
    """A declarations page often lists more than one deductible: one for windstorm or hail (often a
    percentage of Coverage A) and one for all other perils. A policy may give them as
    `deductibles: {wind_hail: {...}, all_other: {...}}`; this returns the policy with the one that
    applies set as `deductible`. `key` is the deductible the coverage walk chose (the form map's
    key). With no choice to make, the policy comes back unchanged."""
    options = policy.get("deductibles")
    if not options:
        return policy
    if key is None:
        key = "all_other" if "all_other" in options else next(iter(options))
    if key not in options:
        raise ValueError(f"the walk chose the {key!r} deductible, but the policy lists only "
                         f"{', '.join(options)}")
    return {**policy, "deductible": options[key]}


def settle_claim(claim: dict, deductible_key: str | None = None,
                 peril_rules: dict | None = None) -> tuple[dict, Settlement]:
    """Settle an already-loaded claim dict. The file and store paths both land here.
    `deductible_key` picks among `policy.deductibles` (see choose_deductible)."""
    if "policy" not in claim or "estimate" not in claim:
        raise ValueError("the claim needs 'policy' and 'estimate' sections")
    policy = Policy.from_dict(choose_deductible(claim["policy"], deductible_key))
    items = [LineItem.from_dict(i) for i in claim["estimate"]]
    s = settle(
        policy,
        items,
        state=claim.get("state"),
        total_loss_dwelling=bool((claim.get("flags") or {}).get("total_loss_dwelling")),
        prior_payments=claim.get("prior_payments", 0),
        peril_rules=peril_rules,
    )
    return claim, s


def settle_claim_file(path: str | Path) -> tuple[dict, Settlement]:
    with open(path, encoding="utf-8") as f:
        claim = yaml.safe_load(f)
    return settle_claim(claim)


def render(claim: dict, s: Settlement) -> str:
    out = [f"Claim {claim.get('id', '?')} | payout", ""]
    out.append(f"{'Coverage'.ljust(32)}{'Repl. cost':>13}{'Deprec.':>12}{'ACV':>13}"
               f"{'Deduct.':>11}{'Pay now':>13}{'Held back':>12}")
    out.append("-" * 106)
    for cov in COVERAGES:
        if cov in s.coverages:
            c = s.coverages[cov]
            out.append(
                f"{s.coverage_labels[cov].ljust(32)}{c.rcv:>13,}{c.depreciation:>12,}{c.acv:>13,}"
                f"{c.deductible_now:>11,}{c.pay_now:>13,}{c.held_back:>12,}"
            )
    out.append("-" * 106)
    out.append(f"{'Total'.ljust(81)}{s.pay_now:>13,}{s.held_back:>12,}")
    out.append("")
    out.append(f"Deductible: {s.deductible_note}")
    if s.prior_payments:
        out.append(f"Already paid: ${s.prior_payments:,}. Net payable now: ${s.net_now:,}.")
    out.append(f"Owed in full once all work is done: ${s.pay_full:,}.")
    out.append("")
    out.append("How it adds up:")
    out += [f"  {line}" for line in s.steps]
    if s.issues:
        out.append("")
        out.append("Check:")
        out += [f"  ! {line}" for line in s.issues]
    return localize("\n".join(out), s.currency)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Work out the payout for a claim file.")
    p.add_argument("claim", help="path to a claim YAML file with policy and estimate sections")
    args = p.parse_args(argv)
    utf8_console()
    claim, s = settle_claim_file(args.claim)
    print(render(claim, s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
