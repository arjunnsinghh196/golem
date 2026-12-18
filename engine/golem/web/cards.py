"""The short labels the workbench's claim cards show: a title ("Wind-driven rain · Harris"), the
line and form ("TX · Homeowners", "TFPA Homeowners"), and the policyholder's own words, quoted
verbatim from the first notice of loss. Display only: nothing here decides anything."""

from __future__ import annotations

import re

FORM_NAMES = {
    "tfpa-ho-2024-10": "TFPA Homeowners",
    "tfpa-tenant-2025-04": "TFPA Tenant",
    "tfpa-condo-2025-03": "TFPA Condominium",
    "nia-bgr-2021": "Bharat Griha Raksha",
}

CAUSE_TITLES = {
    "rain": "Rain damage", "wind": "Wind damage", "hail": "Hail damage", "flood": "Flood",
    "surface_water": "Flood", "storm_surge": "Storm surge", "cyclone": "Cyclone damage",
    "theft": "Theft", "fire": "Fire", "lightning": "Lightning", "explosion": "Explosion",
    "short_circuit": "Short circuit", "water_tank_overflow": "Water tank burst", "seepage": "Seepage",
    "subsidence": "Subsidence", "landslide": "Landslide", "earthquake": "Earthquake",
    "vandalism": "Malicious damage", "vehicle": "Vehicle impact", "impact": "Impact damage",
    "mysterious_disappearance": "Missing property", "plumbing": "Water leak", "water": "Water leak",
    "freezing": "Frozen pipes",
}

NOTICE_NAMES = (("fnol", "first notice of loss"), ("notice", "first notice of loss"),
                ("intimation", "claim intimation"))


def form_name(form: str | None) -> str:
    return FORM_NAMES.get(form or "", (form or "").replace("-", " ").upper())


def title(claim: dict) -> str:
    """'Wind-driven rain', 'Flood · Chennai', 'Short-circuit fire · South West Delhi'."""
    facts = claim.get("facts") or {}
    cause = str(facts.get("cause") or claim.get("peril") or "")
    t = CAUSE_TITLES.get(cause, cause.replace("_", " ").capitalize() or "Property loss")
    if cause == "rain" and facts.get("wind_opening"):
        t = "Wind-driven rain"
    if cause == "short_circuit" and "fire" in (facts.get("ensuing") or []):
        t = "Short-circuit fire"
    loc = claim.get("location") or {}
    place = loc.get("district") or loc.get("county")
    return f"{t} · {place}" if place else t


def kind(claim: dict) -> str:
    """'TX · Homeowners', 'IN · Home'."""
    line = str(claim.get("line") or "homeowners").replace("_", " ").capitalize()
    return f"{str(claim.get('state', '')).upper()} · {line}"


def notice_quote(documents: dict[str, str], claim: dict) -> dict | None:
    """The policyholder's words from the notice of loss, verbatim: the first quoted passage if the
    intake note has one, else the first sentences of its narrative. Falls back to the cause as
    reported in the claim file."""
    for name in sorted(documents):
        low = name.lower()
        label = next((lab for key, lab in NOTICE_NAMES if key in low), None)
        if label is None:
            continue
        text = documents[name]
        quoted = re.search(r'"([^"]{20,400})"', text) or re.search(r"“([^”]{20,400})”", text)
        if quoted:
            words = " ".join(quoted.group(1).split())
        else:
            paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text) if p.strip()]
            body = [p for p in paras[1:] if len(p) > 40] or paras[-1:]
            if not body:
                continue
            sentences = re.split(r"(?<=[.!?])\s+", body[0])
            words = " ".join(sentences[:2])
        return {"text": words, "source": name, "label": label}
    reported = (claim.get("facts") or {}).get("cause_as_reported")
    if reported:
        return {"text": str(reported), "source": "", "label": "the claim file"}
    return None


def card(claim: dict, documents: dict[str, str]) -> dict:
    policy = claim.get("policy") or {}
    return {
        "title": title(claim),
        "kind": kind(claim),
        "form_name": form_name(policy.get("form")),
        "peril_label": title(claim).split(" · ")[0],
        "notice": notice_quote(documents, claim),
    }
