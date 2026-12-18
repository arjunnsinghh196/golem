"""Write the grounded claims: data/claims/grounded/<id>.yaml and a documents folder for each.

"Grounded" means every fact that can be real, is:
  - the storm is a real NOAA Storm Events record (event id, county, time, hail size or gust,
    NOAA's own narrative), quoted into the file's weather report;
  - the policy is the real TFPA Homeowners, Tenant or Condominium form, with the real TFPA
    endorsements (HO-140, HO-400, HO-401, HO-802, HO-803, HO-804);
  - the late-payment claims follow Texas court decisions, and the one built on Texas FAIR Plan
    Ass'n v. Ahmed (14th COA 2022) uses the amounts the court reported.
What stays fictional on purpose: the policyholders, street addresses, policy numbers and line-item
estimates. No real policyholder's file is used (see data/README.md).

The answers are my reasoning from the form and endorsement text, with amounts from tools/grounded/
arith.py, not from Golem. NOT reviewed by a licensed adjuster.

    python tools/grounded/gen.py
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
OUT = ENGINE / "data" / "claims" / "grounded"
NOAA = ENGINE / "data" / "weather" / "storm-events-tx-fl.csv"
AUTHORITY = 25000
WRITER = ("Claude (AI) - grounded in NOAA storm records, the TFPA forms and endorsements and Texas "
          "court decisions; not adjuster-reviewed")
HO, TENANT, CONDO = "tfpa-ho-2024-10", "tfpa-tenant-2025-04", "tfpa-condo-2025-03"
FORM_NAMES = {HO: "TFPA Homeowners Policy (edition 28 Oct 2024)", TENANT: "TFPA Tenant Policy (edition 7 Apr 2025)",
              CONDO: "TFPA Condominium Policy (edition 19 Mar 2025)"}
END_NAMES = {"ho-140": "HO-140 Windstorm and Hail Exclusion Agreement",
             "ho-400": "HO-400 Sudden and Accidental Discharge of Water or Steam ($5,000 per policy period)",
             "ho-401": "HO-401 Sudden and Accidental Discharge of Water or Steam ($5,000 per policy period)",
             "ho-802": "HO-802 Replacement Cost, Coverage A (Dwelling)",
             "ho-803": "HO-803 Replacement Cost for Personal Property",
             "ho-804": "HO-804 Replacement Cost, Coverage A (Dwelling), Except Roof Coverings"}

_EVENTS = {r["event_id"]: r for r in csv.DictReader(NOAA.open(encoding="utf-8"))}


def noaa(*ids: str) -> list[dict]:
    out = []
    for i in ids:
        if i not in _EVENTS:
            raise SystemExit(f"NOAA event {i} is not in {NOAA.name}")
        out.append(_EVENTS[i])
    return out


# --- policies -----------------------------------------------------------------------------------

def ho(a: int, b: int, *ends: str, wh_pct: int = 1, other: int = 1000, rc_dw: int | None = None,
       peril9_paid: int = 0, effective: str = "2023-11-01") -> dict:
    p = {"form": HO, "effective": effective, "limits": {"dwelling": a, "personal_property": b},
         "settlement": {"dwelling": "rc_holdback" if set(ends) & {"ho-802", "ho-804"} else "acv",
                        "personal_property": "rc_holdback" if "ho-803" in ends else "acv"},
         "deductibles": {"wind_hail": {"percent_of_A": wh_pct}, "all_other": {"amount": other}}}
    if ends:
        p["endorsements"] = list(ends)
    if rc_dw:
        p["dwelling_replacement_cost"] = rc_dw
    if peril9_paid:
        p["peril_paid_this_period"] = peril9_paid
    return p


def contents_only(form: str, b: int, ded: int, *ends: str, improvements: int = 0, peril9_paid: int = 0,
                  effective: str = "2023-11-01") -> dict:
    p = {"form": form, "effective": effective, "limits": {"personal_property": b},
         "settlement": {"personal_property": "acv"},
         "deductibles": {"wind_hail": {"amount": ded}, "all_other": {"amount": ded}}}
    if improvements:   # condo unit: alterations, fixtures and additions, at replacement cost
        p["limits"]["dwelling"] = improvements
        p["settlement"]["dwelling"] = "rc_holdback"
    if ends:
        p["endorsements"] = list(ends)
    if peril9_paid:
        p["peril_paid_this_period"] = peril9_paid
    return p


def line(cov: str, item: str, rcv, age=None, life=None, **flags) -> dict:
    out = {"coverage": cov, "item": item, "rcv": rcv}
    if age is not None:
        out["depreciation"] = {"age": age, "life": life}
    out.update({k: v for k, v in flags.items() if v})
    return out


# --- documents ----------------------------------------------------------------------------------

def fmt(x: date) -> str:
    return x.strftime("%d %b %Y").lstrip("0")


def declarations(c: dict) -> str:
    p = c["policy"]
    lim = p["limits"]
    lines = ["TEXAS FAIR PLAN ASSOCIATION - POLICY DECLARATIONS (practice copy)",
             f"Policy number: {c['_policy_no']}", f"Named insured: {c['_insured']}",
             f"Residence premises: {c['_address']}, {c['location']['county']} County, Texas",
             f"Policy period: {p['effective']} to {date.fromisoformat(p['effective']).replace(year=date.fromisoformat(p['effective']).year + 1)}",
             f"Form: {FORM_NAMES[p['form']]}", ""]
    if p["form"] == HO:
        lines += [f"Coverage A - Dwelling ............................ ${lim['dwelling']:,}",
                  f"Coverage B - Personal Property .................. ${lim['personal_property']:,}", ""]
        wh = p["deductibles"]["wind_hail"]
        lines.append(f"Deductible Clause 1 - Windstorm or Hail ......... {wh['percent_of_A']}% of Coverage A "
                     f"(${arith.deductible(p, 'wind_hail'):,.0f})" if "percent_of_A" in wh else
                     f"Deductible Clause 1 - Windstorm or Hail ......... ${wh['amount']:,}")
        lines.append(f"Deductible Clause 2 - All Other Perils .......... ${p['deductibles']['all_other']['amount']:,}")
        if p.get("dwelling_replacement_cost"):
            lines.append(f"Estimated full replacement cost of the dwelling (insurer's valuation): "
                         f"${p['dwelling_replacement_cost']:,}")
    else:
        lines.append(f"Coverage B - Personal Property .................. ${lim['personal_property']:,}")
        if "dwelling" in lim:
            lines.append(f"  of which alterations, fixtures and additions .. ${lim['dwelling']:,}")
        lines += ["", f"Deductible Clause 3 - All Perils ................ ${p['deductibles']['all_other']['amount']:,}"]
    if p.get("peril_paid_this_period"):
        lines.append(f"Paid this policy period under Peril 9 (water discharge): ${p['peril_paid_this_period']:,}")
    lines += ["", "Endorsements: " + ("; ".join(END_NAMES[e] for e in p.get("endorsements", [])) or "none.")]
    return "\n".join(lines)


def estimate_doc(c: dict) -> str:
    out = [f"ESTIMATE OF LOSS - Claim {c['id']}", f"Prepared by: {c['_adjuster']}", ""]
    out.append(f"{'Coverage':<22}{'Item':<60}{'RCV':>11}{'Deprec.':>11}{'ACV':>11}")
    out.append("-" * 115)
    for it in c["estimate"]:
        dep = arith.dep_of(it)
        rcv = arith.money(it["rcv"])
        cov = {"dwelling": "A - Dwelling" if c["policy"]["form"] == HO else "B - Unit additions",
               "personal_property": "B - Pers. Prop."}[it["coverage"]]
        out.append(f"{cov:<22}{it['item'][:59]:<60}{rcv:>11,}{dep:>11,}{rcv - dep:>11,}")
        for flag, text in (("roof_covering", "roof covering"), ("acv_only", "fence / carpet / awning"),
                           ("leak_source", "the appliance or pipe that leaked"),
                           ("special_limit", f"special limit: {str(it.get('special_limit', '')).replace('_', ' ')}")):
            if it.get(flag):
                out.append(f"{'':<22}  ({text})")
    out += ["-" * 115, "Depreciation is straight-line on age over useful life. Deductible and limits not applied."]
    return "\n".join(out)


def weather_doc(c: dict, events: list[dict], note: str = "") -> str:
    out = [f"WEATHER VERIFICATION - Claim {c['id']}",
           "Source: NOAA National Centers for Environmental Information, Storm Events Database",
           "        https://www.ncei.noaa.gov/stormevents/ (public domain)",
           f"Searched: {c['location']['county']} County, Texas, within 3 days of {c['facts']['date_of_loss']}", ""]
    if not events:
        out.append("No matching event is recorded for the county in that window.")
    for e in events:
        mag = ""
        if e["magnitude"]:
            mag = f"{float(e['magnitude']):g} in. hail" if e["event_type"] == "Hail" else f"{float(e['magnitude']):g} kt"
        where = f"{e['area']} County" if e["area_type"] == "C" else f"{e['area']} (NWS forecast zone)"
        out += [f"NOAA event {e['event_id']}: {e['event_type']}{', ' + mag if mag else ''}, {where}",
                f"  Began {e['begin'].replace('T', ' ')} local; ended {e['end'].replace('T', ' ')}",
                f"  NOAA narrative: {e['narrative']}" if e["narrative"] else "", ""]
    if note:
        out += ["", note]
    return "\n".join(x for x in out if x is not None)


# --- the claim ----------------------------------------------------------------------------------

def claim(cid: str, peril: str, summary: str, *, county: str, loss: str, facts: dict, pol: dict,
          decision: str, clause_ids: list[str], reasoning: str, insured: str, address: str,
          fnol: str, inspection: str, estimate: list[dict] | None = None, ded: str | None = None,
          prior: int = 0, peril9: bool = False, weather: list[dict] | None = None, weather_note: str = "",
          escalate: bool = False, escalate_reason: str | None = None, triggers: list[str] | None = None,
          events: dict | None = None, as_of: str | None = None, extra: list[tuple[str, str]] | None = None,
          payments: list[dict] | None = None, appraisal: dict | None = None, interest_owed: bool = False,
          traps: list[str] | None = None, grounded_in: list[str] | None = None, confidence: str = "high",
          adjuster: str = "R. Okafor, staff adjuster") -> dict:
    loss_d = date.fromisoformat(loss)
    if events is None:
        notice = loss_d + timedelta(days=1)
        events = {"notice_received": notice.isoformat(), "acknowledged": (notice + timedelta(days=3)).isoformat()}
        as_of = as_of or (notice + timedelta(days=6)).isoformat()
    assert as_of, cid
    amount = amount_full = None
    if decision in ("pay", "pay_in_part"):
        assert estimate and ded, cid
        now, full = arith.settle(pol, estimate, ded, peril9, prior)
        amount, amount_full = float(now), float(full)
        if amount > AUTHORITY:
            assert escalate, f"{cid}: ${amount:,.2f} is over authority"
    c: dict = {"id": cid, "state": "TX", "line": "homeowners", "peril": peril, "summary": " ".join(summary.split()),
               "location": {"county": county, "state": "TX"}, "as_of": as_of,
               "facts": {"date_of_loss": loss, **facts}, "policy": pol}
    if estimate:
        c["estimate"] = estimate
    if prior:
        c["prior_payments"] = prior
    if payments:
        c["payments"] = payments
    if appraisal:
        c["appraisal"] = appraisal
    c["events"] = events
    c["settings"] = {"authority_limit": AUTHORITY}
    ans = {"decision": decision, "amount": amount, "amount_full": amount_full if amount_full != amount else None,
           "deductible": ded, "reasoning": " ".join(reasoning.split()), "clause_ids": clause_ids,
           "escalate": escalate, "escalate_reason": escalate_reason, "triggers": triggers or [],
           "traps": traps or []}
    if interest_owed:
        ans["interest"] = float(arith.interest(events["all_items_received"], payments or [],
                                               arith.money(appraisal["award_amount"]) - arith.deductible(pol, ded or "all_other"),
                                               as_of))
    c["answer"] = {k: v for k, v in ans.items() if v is not None}
    c["grounded_in"] = grounded_in or []
    c["review"] = {"written_by": WRITER, "reviewed_on": None, "confidence": confidence}
    c["_insured"], c["_address"], c["_adjuster"] = insured, address, adjuster
    c["_policy_no"] = "TFP-" + str(zlib.crc32(cid.encode()) % 10_000_000).zfill(7)
    c["_fnol"] = (f"FIRST NOTICE OF LOSS - Claim {cid}\nReported: {fmt(date.fromisoformat(events['notice_received']))} "
                  f"by {insured} (named insured)\nDate of loss: {fmt(loss_d)}\nProperty: {address}, {county} County, TX\n\n"
                  + " ".join(fnol.split()))
    c["_inspection"] = f"FIELD INSPECTION REPORT - Claim {cid}\nAdjuster: {adjuster}\n\n" + " ".join(inspection.split())
    c["_weather"] = None if weather is None else weather_doc(c, weather, weather_note)
    c["_extra"] = extra or []
    return c


def write(c: dict) -> None:
    folder = c["id"].lower()
    docdir = OUT / folder
    if docdir.exists():
        shutil.rmtree(docdir)
    docdir.mkdir(parents=True)
    docs = [("01-declarations.txt", declarations(c)), ("02-first-notice.txt", c["_fnol"]),
            ("03-inspection-report.txt", c["_inspection"])]
    if c.get("estimate"):
        docs.append(("04-estimate.txt", estimate_doc(c)))
    if c["_weather"] is not None:
        docs.append((f"{len(docs) + 1:02d}-weather-noaa.txt", c["_weather"]))
    for name, text in c["_extra"]:
        docs.append((f"{len(docs) + 1:02d}-{name}.txt", text))
    for name, text in docs:
        (docdir / name).write_text(text.strip() + "\n", encoding="utf-8")
    out = {k: v for k, v in c.items() if not k.startswith("_")}
    out["documents_dir"] = folder
    out["documents"] = [n for n, _ in docs]
    order = ["id", "state", "line", "peril", "summary", "location", "documents_dir", "as_of", "facts", "policy",
             "estimate", "prior_payments", "payments", "appraisal", "documents", "events", "settings", "answer",
             "grounded_in", "review"]
    header = ("# Grounded practice claim: the storm, the policy form and endorsements, and (where cited) the court\n"
              "# decision are real; the policyholder, address and estimate lines are fictional. The answer is\n"
              "# reasoned from the form text, NOT reviewed by a licensed adjuster. See README.md here.\n")
    text = yaml.safe_dump({k: out[k] for k in order if k in out}, sort_keys=False, allow_unicode=True, width=100,
                          default_flow_style=None)
    (OUT / f"{folder}.yaml").write_text(header + text, encoding="utf-8")


def main() -> int:
    from claims import ALL  # noqa: PLC0415
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.yaml"):
        old.unlink()
    built = [c for make in ALL for c in make()]
    ids = [c["id"] for c in built]
    assert len(ids) == len(set(ids)), "duplicate claim id"
    for c in built:
        write(c)
    print(f"{len(built)} grounded claims -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
