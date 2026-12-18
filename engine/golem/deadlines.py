"""Claim-handling deadlines, computed from the state rule files in golem/rules/.

For each deadline we report:
- due:    the statutory date under our reading of the rule.
- act_by: the safe date. Business-day periods are recounted skipping weekends only (no
          holidays), any date that lands on a non-business day steps back to the
          business day before, and pauses (Florida tolling) are ignored. No reading of the
          statute gives an earlier date.
- status: waiting (trigger not recorded), open, met, missed (done late), overdue
          (not done, past due) or not_applicable.

Run on a claim file:
    python -m golem.deadlines data/claims/examples/tx-water-001.yaml --as-of 2027-01-20
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import yaml

from golem.calendar import WEEKENDS, Calendar
from golem.errors import DataError

RULES_DIR = Path(__file__).parent / "rules"


def _as_date(v: object) -> date | None:
    """Coerce a date or an ISO (YYYY-MM-DD) string to a date; None stays None. Claim data that
    comes back from the store (JSON) carries dates as strings, so the engine accepts both."""
    if v is None or isinstance(v, date):
        return v  # datetime is a date subclass; good enough for day-level deadlines
    if isinstance(v, str):
        try:
            return date.fromisoformat(v)
        except ValueError:
            raise DataError(f"bad date {v!r}: use YYYY-MM-DD") from None
    raise DataError(f"expected a date, got {type(v).__name__}: {v!r}")


# ---------------------------------------------------------------------------
# Inputs and outputs


@dataclass
class Claim:
    id: str
    state: str
    events: dict[str, date] = field(default_factory=dict)
    flags: dict[str, bool] = field(default_factory=dict)
    # Florida only
    oir_extension_days: int = 0
    mediation: list[dict] = field(default_factory=list)  # {start, end}
    info_requests: list[dict] = field(default_factory=list)  # {sent, received_by_policyholder, info_received}

    @classmethod
    def from_dict(cls, d: dict) -> Claim:
        return cls(
            id=str(d["id"]),
            state=str(d["state"]).upper(),
            events={k: dt for k, v in (d.get("events") or {}).items()
                    if v is not None and (dt := _as_date(v)) is not None},
            flags=d.get("flags") or {},
            oir_extension_days=int(d.get("oir_extension_days") or 0),
            mediation=[{**m, "start": _as_date(m.get("start")), "end": _as_date(m.get("end"))}
                       for m in (d.get("mediation") or [])],
            info_requests=[{**r, "sent": _as_date(r.get("sent")),
                            "received_by_policyholder": _as_date(r.get("received_by_policyholder")),
                            "info_received": _as_date(r.get("info_received"))}
                           for r in (d.get("info_requests") or [])],
        )

    @classmethod
    def load(cls, path: str | Path) -> Claim:
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(yaml.safe_load(f))


@dataclass
class Deadline:
    id: str
    title: str
    kind: str  # "deadline" or "exposure"
    cites: list[str]
    trigger: str
    trigger_date: date | None = None
    due: date | None = None
    act_by: date | None = None
    done_date: date | None = None
    status: str = "waiting"
    days_left: int | None = None
    days_to_act: int | None = None  # days until the safe act-by date (negative once it has passed)
    late_by: int | None = None
    adjustments: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def urgent(self) -> bool:
        return self.status == "open" and self.days_to_act is not None and self.days_to_act <= 2


# ---------------------------------------------------------------------------
# Rules


def load_rules(state: str) -> dict:
    path = RULES_DIR / f"{state.lower()}.yaml"
    if not path.exists():
        raise ValueError(f"no rules for state {state!r} (looked for {path.name})")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def known_events(rules: dict) -> set[str]:
    names = set()
    for r in rules["deadlines"]:
        names.add(r["trigger"])
        names.add(r["done_when"])
        for v in r.get("variants", []):
            if "trigger" in v:
                names.add(v["trigger"])
        if "extension" in r:
            names.add(r["extension"]["trigger"])
        names |= {t["event"] for t in r.get("trigger_any", [])}
    return names


def _label(event: str) -> str:
    return event.replace("_", " ")


# ---------------------------------------------------------------------------
# Pauses (Florida tolling)


def _overlap_days(start: date, end: date, window_start: date, window_end: date) -> int:
    """Days in [start, end) that fall inside [window_start, window_end)."""
    return max(0, (min(end, window_end) - max(start, window_start)).days)


def _apply_pauses(trigger: date, due: date, pauses: list[tuple[date, date]]) -> date:
    """Push `due` back by the paused days that fall before it.

    Moving the date can bring another pause into the window, so repeat until stable.
    """
    base = due
    current = due
    while True:
        paused = sum(_overlap_days(s, e, trigger, current) for s, e in pauses)
        nxt = base + timedelta(days=paused)
        if nxt == current:
            return current
        current = nxt


def _florida_pauses(claim: Claim, rules: dict, as_of: date) -> tuple[list[tuple[date, date]], list[str]]:
    """Tolling periods under s. 627.70131(8), and notes explaining them."""
    tolling = rules.get("tolling")
    if not tolling:
        return [], []
    cite = tolling["cite"]
    pauses: list[tuple[date, date]] = []
    notes: list[str] = []
    ongoing_end = as_of + timedelta(days=1)

    # (a) mediation or contractual ADR
    for m in claim.mediation:
        start, end = m.get("start"), m.get("end")
        if not start:
            continue
        pauses.append((start, end or ongoing_end))
        if end:
            notes.append(f"Clock paused for mediation {start:%d %b} to {end:%d %b} ({cite}(a)).")
        else:
            notes.append(f"Clock paused for mediation since {start:%d %b}, still running ({cite}(a)).")

    # (b) policyholder late with requested information
    ir = tolling.get("info_request")
    if ir and claim.info_requests:
        pay_rule = next(r for r in rules["deadlines"] if r["id"] == ir["deadline_id"])
        notice = claim.events.get(pay_rule["trigger"])
        pay_due = None
        if notice:
            pay_due = notice + timedelta(days=pay_rule["period"]["days"])
            pay_due += timedelta(days=_office_extension(claim, rules, pay_rule["id"])[0])
            pay_due = _apply_pauses(notice, pay_due, pauses)  # mediation only, at this point
        for req in claim.info_requests:
            sent, received, provided = req.get("sent"), req.get("received_by_policyholder"), req.get("info_received")
            if not received:
                notes.append("An information request has no date the policyholder received it, so no pause is counted.")
                continue
            if pay_due and sent and sent > pay_due - timedelta(days=ir["min_days_before_pay_or_deny"]):
                notes.append(
                    f"Request sent {sent:%d %b} is less than {ir['min_days_before_pay_or_deny']} days before the "
                    f"pay-or-deny deadline, so it does not pause the clock ({cite}(b))."
                )
                continue
            # The policyholder has `grace_days` after receiving the request. The pause starts the
            # day after that window closes (the shorter, safer reading) and ends on receipt.
            start = received + timedelta(days=ir["grace_days"] + 1)
            if provided and provided <= start:
                continue
            pauses.append((start, provided or ongoing_end))
            if provided:
                notes.append(f"Clock paused {start:%d %b} to {provided:%d %b} while waiting on "
                             f"requested information ({cite}(b)).")
            else:
                notes.append(f"Clock paused since {start:%d %b} while waiting on requested information ({cite}(b)).")
    return pauses, notes


def _office_extension(claim: Claim, rules: dict, deadline_id: str) -> tuple[int, str | None]:
    ext = rules.get("office_extension")
    if not ext or claim.oir_extension_days <= 0:
        return 0, None
    days = claim.oir_extension_days
    cap = (ext.get("max_days") or {}).get(deadline_id)
    note = None
    if cap is not None and days > cap:
        note = (f"The office order gives {days} days, but the law caps this deadline at "
                f"{cap} extra days ({ext['cite']}).")
        days = cap
    return days, note


# ---------------------------------------------------------------------------
# The calculation


def compute(claim: Claim, as_of: date) -> list[Deadline]:
    rules = load_rules(claim.state)
    unknown = set(claim.events) - known_events(rules)
    if unknown:
        raise ValueError(f"unknown event(s) for {claim.state}: {', '.join(sorted(unknown))}")

    cal = Calendar(rules["calendar"])
    pauses, pause_notes = _florida_pauses(claim, rules, as_of)
    results = []

    for rule in rules["deadlines"]:
        trigger = rule["trigger"]
        period = dict(rule["period"])
        cites = [rule["cite"]]
        for v in rule.get("variants", []):
            if claim.flags.get(v["when"]):
                trigger = v.get("trigger", trigger)
                period = dict(v.get("period", period))
                if v["cite"] not in cites:
                    cites.append(v["cite"])

        d = Deadline(
            id=rule["id"],
            title=rule["title"],
            kind=rule.get("kind", "deadline"),
            cites=cites,
            trigger=trigger,
            notes=list(rule.get("notes", [])),
        )
        results.append(d)

        if rule.get("only_if") and not claim.flags.get(rule["only_if"]):
            d.status = "not_applicable"
            continue
        skips = rule.get("skip_if") or []
        if any(claim.flags.get(f) for f in ([skips] if isinstance(skips, str) else skips)):
            d.status = "not_applicable"
            continue

        d.trigger_date = claim.events.get(trigger)
        # "Within 7 days of the survey report, or of 15 days after the surveyor was appointed,
        # whichever is earlier": the clock starts at the earliest of several events.
        if rule.get("trigger_any"):
            options = [(claim.events[t["event"]] + timedelta(days=t.get("after_days", 0)), t)
                       for t in rule["trigger_any"] if claim.events.get(t["event"])]
            if options:
                start_on, chosen = min(options, key=lambda o: o[0])
                d.trigger_date = start_on
                if chosen["event"] != trigger or chosen.get("after_days"):
                    d.adjustments.append(
                        f"The clock started {start_on:%d %b}: {chosen.get('after_days', 0)} days after "
                        f"'{_label(chosen['event'])}', the earlier of the events that start it.")
        if d.trigger_date is None:
            d.status = "waiting"
            continue

        due = cal.add(d.trigger_date, period["days"], period["unit"])
        strict = WEEKENDS.add(d.trigger_date, period["days"], period["unit"])
        start = d.trigger_date

        # Texas s. 542.056(d): notice that more time is needed, sent within the period.
        ext = rule.get("extension")
        if ext and claim.events.get(ext["trigger"]):
            ext_date = claim.events[ext["trigger"]]
            if ext_date <= due:
                due = cal.add(ext_date, ext["period"]["days"], ext["period"]["unit"])
                strict = WEEKENDS.add(ext_date, ext["period"]["days"], ext["period"]["unit"])
                start = ext_date
                cites.append(ext["cite"])
                d.adjustments.append(
                    f"Extended: the claimant was told on {ext_date:%d %b} that more time is needed, "
                    f"so the decision is due {ext['period']['days']} days after that ({ext['cite']})."
                )
            else:
                d.adjustments.append(
                    f"The notice asking for more time went out {ext_date:%d %b}, after the {due:%d %b} "
                    f"deadline, so it does not extend it ({ext['cite']})."
                )

        # Texas s. 542.059(b): declared catastrophe adds 15 days.
        cat = rules.get("catastrophe")
        if cat and claim.flags.get(cat["when"]):
            add = cat["add"]
            due = cal.add(due, add["days"], add["unit"])
            strict = WEEKENDS.add(strict, add["days"], add["unit"])
            cites.append(cat["cite"])
            d.adjustments.append(f"Declared catastrophe: {add['days']} extra days ({cat['cite']}).")

        # Florida s. 627.70131(5)(a)1.: office order adds time.
        extra, cap_note = _office_extension(claim, rules, rule["id"])
        if extra:
            due += timedelta(days=extra)
            strict += timedelta(days=extra)
            cites.append(rules["office_extension"]["cite"])
            d.adjustments.append(f"Office of Insurance Regulation order: {extra} extra days.")
        if cap_note:
            d.adjustments.append(cap_note)

        # Florida s. 627.70131(8): pauses.
        if pauses:
            paused_due = _apply_pauses(start, due, pauses)
            if paused_due != due:
                # The safe date ignores pauses: whether a pause applies is a judgement call.
                d.adjustments.append(
                    f"Clock paused {(paused_due - due).days} days (details below). "
                    "The act-by date ignores the pause."
                )
                cites.append(rules["tolling"]["cite"])
                due = paused_due

        d.due = due
        d.act_by = cal.on_or_before(min(strict, due))

        done = claim.events.get(rule["done_when"])
        if done:
            d.done_date = done
            if done <= due:
                d.status = "met"
            else:
                d.status = "missed"
                d.late_by = (done - due).days
        elif as_of > due:
            d.status = "overdue"
            d.late_by = (as_of - due).days
        else:
            d.status = "open"
            d.days_left = (due - as_of).days
            d.days_to_act = (d.act_by - as_of).days

    if pause_notes:
        for d in results:
            if any("paused" in a for a in d.adjustments):
                d.notes = d.notes + pause_notes
    return results


# ---------------------------------------------------------------------------
# Command line


STATE_NAMES = {"TX": "Texas", "FL": "Florida", "IN": "India (IRDAI)"}


def _fmt(d: date | None) -> str:
    return f"{d:%a %d %b %Y}" if d else "-"


def _status_text(d: Deadline) -> str:
    if d.status == "met":
        return f"met ({d.done_date:%d %b})"
    if d.status == "missed":
        return f"MISSED, done {d.late_by} day(s) late"
    if d.status == "overdue":
        return f"OVERDUE by {d.late_by} day(s)"
    if d.status == "open":
        if d.urgent and d.days_to_act is not None and d.days_to_act < 0:
            tag = "  << past the safe date, act now"
        elif d.urgent:
            tag = "  << act now"
        else:
            tag = ""
        return f"open, {d.days_left} day(s) left{tag}"
    if d.status == "waiting":
        return f"waiting for '{_label(d.trigger)}'"
    return "not applicable"


def render(claim: Claim, as_of: date, results: list[Deadline]) -> str:
    lines = [f"Claim {claim.id} | {STATE_NAMES.get(claim.state, claim.state)} | as of {as_of:%a %d %b %Y}", ""]
    w = max(len(d.title) for d in results)
    lines.append(f"{'Deadline'.ljust(w)}  {'Due'.ljust(16)}  {'Act by'.ljust(16)}  Status")
    lines.append("-" * (w + 60))
    for d in results:
        lines.append(f"{d.title.ljust(w)}  {_fmt(d.due).ljust(16)}  {_fmt(d.act_by).ljust(16)}  {_status_text(d)}")
    lines.append("")
    for d in results:
        if d.status in ("not_applicable",):
            continue
        extra = d.adjustments + d.notes
        lines.append(f"* {d.title}: {'; '.join(d.cites)}")
        for e in extra:
            lines.append(f"    - {e}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Show claim-handling deadlines for a claim file.")
    p.add_argument("claim", help="path to a claim YAML file")
    p.add_argument("--as-of", help="date to measure from, YYYY-MM-DD (default: today)")
    args = p.parse_args(argv)
    from golem.cli import utf8_console  # noqa: PLC0415
    utf8_console()
    as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()
    claim = Claim.load(args.claim)
    print(render(claim, as_of, compute(claim, as_of)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
