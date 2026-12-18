"""Write the Indian claims: data/claims/india/<id>.yaml and a documents folder for each.

What is real in each claim:
  - the weather: India Meteorological Department records for Cyclone Michaung (Chennai and
    neighbouring districts, Dec 2023) and Cyclone Biparjoy (Kutch, Devbhumi Dwarka and Jamnagar,
    June 2023), quoted from data/weather/imd-events-in.csv with the IMD document and page;
  - the policy: the Bharat Griha Raksha standard wording as filed by New India Assurance
    (UIN IRDAN190RP0010V02202021);
  - the timelines, interest and penalties: the IRDAI Master Circular on Protection of
    Policyholders' Interests, 2024, and the RBI Bank Rate.
What is fictional on purpose: the policyholders, addresses, policy numbers, surveyors and the
line-item amounts. No real policyholder's file is used.

The answers are my reasoning from the wording and the circular, with amounts from
tools/india/arith.py, not from Golem. NOT reviewed by a licensed surveyor or claims manager.

    python -I tools/india/gen.py
"""

from __future__ import annotations

import csv
import shutil
import sys
import zlib
from datetime import date, timedelta
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arith  # noqa: E402

ENGINE = Path(__file__).resolve().parents[2]
OUT = ENGINE / "data" / "claims" / "india"
IMD = ENGINE / "data" / "weather" / "imd-events-in.csv"
FORM = "nia-bgr-2021"
FORM_NAME = "Bharat Griha Raksha Policy, standard wording as filed by New India Assurance (UIN IRDAN190RP0010V02202021)"
AUTHORITY = 500000
WRITER = ("Claude (AI) - grounded in IMD cyclone records, the Bharat Griha Raksha wording and the IRDAI "
          "2024 Master Circular; not reviewed by a licensed surveyor")
CIRCULAR = "IRDAI Master Circular on Protection of Policyholders' Interests, 2024"

_IMD = {r["event_id"]: r for r in csv.DictReader(IMD.open(encoding="utf-8"))}

OK = {"sudden": True, "intentional": False, "use": "residence", "property_removed_from_home": False,
      "unendorsed_extension_over_10pct": False}
THEFT_OK = {"theft_outside_home": False, "attached_outside_unsecured": False}


def d(s: str) -> date:
    return date.fromisoformat(s)


def rs(x) -> str:
    """Rs 12,34,567.00 (Indian grouping) for the documents."""
    whole, _, frac = f"{arith.r(x):.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "Rs " + ",".join(parts + [tail]) + "." + frac


def bgr(building: int | None = None, contents: int | None = None, valuables: int | None = None,
        rent: int | None = None, start: str = "2023-04-01") -> dict:
    p: dict = {"form": FORM, "effective": start, "limits": {}, "settlement": {}, "deductible": {"amount": 0}}
    if building:
        p["limits"]["dwelling"] = building
        p["settlement"]["dwelling"] = "rc_no_holdback"
        p["settlement"]["personal_property"] = "rc_no_holdback"
    if contents:
        p["limits"]["personal_property"] = contents
        p["settlement"]["personal_property"] = "rc_no_holdback"
    if rent:
        p["limits"]["loss_of_use"] = rent
        p["settlement"]["loss_of_use"] = "rc_no_holdback"
    if valuables:
        p["special_limits"] = {"valuables": valuables}
    return p


def line(cov: str, item: str, rcv, **kw) -> dict:
    return {"coverage": cov, "item": item, "rcv": rcv, **kw}


def timeline(notice: str, appoint: int = 1, report: int | None = 10, decide: int | None = 5,
             pay: int | None = 2) -> dict:
    """Dates from the notice: surveyor appointed after `appoint` days, report `report` days after
    that, decision `decide` days after the report, payment `pay` days after the decision."""
    ev = {"notice_received": d(notice)}
    ev["surveyor_appointed"] = ev["notice_received"] + timedelta(days=appoint)
    if report is not None:
        ev["survey_report_received"] = ev["surveyor_appointed"] + timedelta(days=report)
        if decide is not None:
            ev["decision_sent"] = ev["survey_report_received"] + timedelta(days=decide)
            if pay is not None:
                ev["paid"] = ev["decision_sent"] + timedelta(days=pay)
    return {k: v.isoformat() for k, v in ev.items()}


def claim(cid: str, peril: str, summary: str, *, district: str, region: str, loss: str, facts: dict,
          pol: dict, decision: str, clause_ids: list[str], reasoning: str, events: dict, as_of: str,
          insured: str, address: str, intimation: str, survey: str, estimate: list[dict] | None = None,
          imd: tuple[str, ...] = (), extra_docs: dict[str, str] | None = None, flags: dict | None = None,
          escalate: bool = False, triggers: list[str] | None = None, traps: list[str] | None = None,
          delay_money=None, grounded_in: list[str] | None = None, owed=None, payments=None,
          surveyor: str = "R. Venkatesan, Surveyor and Loss Assessor (practice file)") -> dict:
    estimate = estimate or []
    c: dict = {
        "id": cid, "state": "IN", "line": "home", "peril": peril, "summary": summary,
        "location": {"country": "India", "state": region, "district": district},
        "documents_dir": cid.lower(), "as_of": as_of,
        "facts": {"date_of_loss": loss, **facts},
        "policy": pol,
    }
    if estimate:
        c["estimate"] = estimate
    if flags:
        c["flags"] = flags
    if owed is not None:
        c["owed"] = owed
    if payments:
        c["payments"] = payments
    c["events"] = events
    c["settings"] = {"authority_limit": AUTHORITY}
    amount = arith.settle(pol, estimate) if decision in ("pay", "pay_in_part") and estimate else None
    ans: dict = {"decision": decision}
    if amount is not None:
        ans["amount"] = float(amount)
    ans.update({"reasoning": " ".join(reasoning.split()), "clause_ids": clause_ids,
                "escalate": escalate, "triggers": triggers or []})
    if traps:
        ans["traps"] = traps
    if delay_money is not None:
        ans["delay_money"] = float(arith.r(delay_money))
    c["answer"] = ans
    c["grounded_in"] = (grounded_in or []) + [f"IMD record {i}" for i in imd] + [FORM_NAME]
    c["review"] = {"written_by": WRITER, "reviewed_on": None, "confidence": "medium"}

    docs = {
        "01-policy-schedule.txt": schedule(cid, insured, address, district, region, pol),
        "02-claim-intimation.txt": (f"CLAIM INTIMATION - {cid}\nReceived: {fmt(d(events['notice_received']))}\n"
                                    f"Insured: {insured}\nRisk location: {address}, {district} district, {region}\n"
                                    f"Date of loss: {fmt(d(loss))}\n\n" + " ".join(intimation.split())),
        "03-survey-report.txt": survey_doc(cid, surveyor, events, survey, estimate),
    }
    if imd:
        docs["04-imd-weather.txt"] = imd_doc(imd)
    docs.update(extra_docs or {})
    c["documents"] = list(docs)
    c["_docs"] = docs
    return c


def fmt(x: date) -> str:
    return f"{x:%d %b %Y}"


def schedule(cid, insured, address, district, region, pol) -> str:
    lim = pol["limits"]
    lines = ["POLICY SCHEDULE (practice file: a fictional policy, not issued by any insurer)",
             f"Policy wording: {FORM_NAME}",
             f"Policy number: BGR-PR-{zlib.crc32(cid.encode()) % 10_000_000:07d}",
             f"Insured: {insured}", f"Risk location: {address}, {district} district, {region}",
             f"Period: {fmt(d(pol['effective']))} to {fmt(d(pol['effective']) + timedelta(days=364))}", ""]
    if "dwelling" in lim:
        lines.append(f"Home Building, sum insured (declared cost of construction): {rs(lim['dwelling'])}")
    if "personal_property" in lim:
        lines.append(f"Home Contents (General Contents), sum insured: {rs(lim['personal_property'])}")
    elif "dwelling" in lim:
        lines.append("Home Contents: built-in cover (20% of the building sum insured, at most Rs 10 lakh; Clause D.2.b)")
    if pol.get("special_limits", {}).get("valuables"):
        lines.append(f"Optional cover: Valuable Contents on agreed value basis, {rs(pol['special_limits']['valuables'])}")
    else:
        lines.append("Optional cover for Valuable Contents: not opted")
    if "loss_of_use" in lim:
        lines.append(f"Loss of rent / alternative accommodation, sum insured for 12 months: {rs(lim['loss_of_use'])}")
    lines += ["Excess: nil", "Waiver of underinsurance: applies (Clause I)"]
    return "\n".join(lines)


def survey_doc(cid, surveyor, events, text, estimate) -> str:
    out = [f"SURVEY REPORT - {cid}", f"Surveyor: {surveyor}"]
    if events.get("surveyor_appointed"):
        out.append(f"Appointed: {fmt(d(events['surveyor_appointed']))}")
    if events.get("survey_report_received"):
        out.append(f"Report submitted: {fmt(d(events['survey_report_received']))}")
    out += ["", " ".join(text.split()), ""]
    if estimate:
        out.append("ASSESSMENT (repair or replacement cost; Bharat Griha Raksha has no depreciation or excess)")
        for e in estimate:
            tag = f"  [{e['special_limit'].replace('_', ' ')}]" if e.get("special_limit") else ""
            out.append(f"  {e['coverage'].replace('_', ' '):20} {e['item'][:60]:60} {rs(e['rcv']):>18}{tag}")
    return "\n".join(out)


def imd_doc(ids) -> str:
    out = ["WEATHER: INDIA METEOROLOGICAL DEPARTMENT RECORDS", ""]
    for i in ids:
        if i not in _IMD:
            raise SystemExit(f"IMD record {i} is not in {IMD.name}")
        e = _IMD[i]
        mag = f", {e['magnitude']} {e['magnitude_type']}" if e["magnitude"] else ""
        out += [f"{e['event_type']}{mag}, {e['area']} district, {e['begin']} to {e['end']} (record {i})",
                f"  {e['narrative']}", f"  Source: {e['source_file']}", ""]
    out.append("A district-wide record: it shows the event, not that this house was damaged.")
    return "\n".join(out)


def write(claims: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    for old in OUT.iterdir():
        if old.is_dir():
            shutil.rmtree(old)
    head = ("# Indian practice claim: the weather (IMD), the policy wording (Bharat Griha Raksha) and the\n"
            "# IRDAI timelines are real; the policyholder, address and amounts are fictional. The answer is\n"
            "# reasoned from the wording, NOT reviewed by a licensed surveyor. See README.md here.\n")
    for c in claims:
        docs = c.pop("_docs")
        folder = OUT / c["documents_dir"]
        folder.mkdir()
        for name, text in docs.items():
            (folder / name).write_text(text + "\n", encoding="utf-8")
        (OUT / f"{c['id'].lower()}.yaml").write_text(
            head + yaml.safe_dump(c, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")


def main() -> int:
    from claims import ALL  # noqa: PLC0415
    claims = [c for group in ALL for c in group()]
    ids = [c["id"] for c in claims]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate claim ids")
    write(claims)
    print(f"{len(claims)} Indian claims -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
