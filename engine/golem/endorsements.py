"""Policy endorsements as data: what each one changes in the form it is attached to.

An endorsement is a short form that amends the policy: it can take a peril out (HO-140 removes
windstorm and hail on the coast), add one (HO-400 adds sudden discharge of water, capped at
$5,000 a policy period), or change how losses settle (HO-802 pays the dwelling at replacement
cost). Each lives in golem/rules/endorsements/<id>.yaml with the endorsement's own words for every
clause it cites, so the coverage walk and the payout cite the endorsement the way they cite the
form.

    from golem import endorsements
    m = endorsements.apply(coverage.load_map("tfpa-ho-2024-10"), ["ho-140"])
"""

from __future__ import annotations

import copy
from pathlib import Path

import yaml

RULES = Path(__file__).resolve().parent / "rules" / "endorsements"
SETTLEMENT_KEYS = ("dwelling", "other_structures", "personal_property")


def known() -> list[str]:
    return sorted(p.stem for p in RULES.glob("*.yaml"))


def load(endorsement_id: str) -> dict:
    key = str(endorsement_id).strip().lower()
    path = RULES / f"{key}.yaml"
    if not path.exists():
        raise ValueError(f"Unknown endorsement {endorsement_id!r}. Known: {', '.join(known())}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def for_form(ids, form_id: str) -> list[dict]:
    """Load each endorsement and check it can be attached to this form."""
    out = []
    for e in (load(i) for i in ids or []):
        if form_id not in e.get("applies_to", []):
            raise ValueError(f"Endorsement {e['id'].upper()} does not attach to form {form_id} "
                             f"(it is for {', '.join(e.get('applies_to', []))})")
        out.append(e)
    return out


def clauses(ids, form_id: str) -> dict[str, str]:
    """Clause address -> the endorsement's own words, for every endorsement listed."""
    out: dict[str, str] = {}
    for e in for_form(ids, form_id):
        out.update({a: " ".join(str(t).split()) for a, t in (e.get("clauses") or {}).items()})
    return out


def apply(m: dict, ids, form_id: str | None = None) -> dict:
    """A copy of the coverage map with the endorsements applied, in the order listed."""
    form_id = form_id or m["form"]
    out = copy.deepcopy(m)
    out["endorsements"] = []
    out.setdefault("questions", {})
    for e in for_form(ids, form_id):
        out["endorsements"].append(e["id"])
        for peril_id, info in (e.get("remove_perils") or {}).items():
            peril = next((p for p in out["perils"] if p["id"] == peril_id), None)
            if peril is None:
                raise ValueError(f"{e['id']}: the form has no peril {peril_id!r} to remove")
            out["perils"].remove(peril)
            for cause in peril["causes"]:
                out.setdefault("no_peril", {})[cause] = {"clauses": list(info["clauses"]), "why": info["why"]}
        for peril in e.get("add_perils") or []:
            out["perils"].append(copy.deepcopy(peril))
            for cause in peril["causes"]:
                (out.get("no_peril") or {}).pop(cause, None)
        s = e.get("settlement") or {}
        covs = [k.replace("_", " ") for k in SETTLEMENT_KEYS if k in s]
        if covs:
            out.setdefault("endorsement_settlement", []).append(
                f"Endorsement {e['id'].upper()} changes this: {' and '.join(covs)} at replacement cost "
                f"({s['clause']}), actual cash value until the work is done ({s.get('holdback_clause', s['clause'])}).")
        for cause, extra in (e.get("no_peril_clauses") or {}).items():
            entry = (out.get("no_peril") or {}).get(cause)
            if entry:
                entry["clauses"] = list(entry["clauses"]) + [c for c in extra if c not in entry["clauses"]]
        out["questions"].update(e.get("questions") or {})
    return out


def settlement(ids, form_id: str) -> dict:
    """How the endorsements change loss settlement, merged in order. Returns
    {'basis': {coverage: basis}, 'clauses': {coverage: clause}, 'acv_items': {...} | None,
     'insurance_to_value': {...} | None, 'small_loss': {...} | None, 'holdback': {coverage: (clause, days)}}."""
    out: dict = {"basis": {}, "clauses": {}, "acv_items": None, "insurance_to_value": None,
                 "small_loss": None, "holdback": {}}
    for e in for_form(ids, form_id):
        s = e.get("settlement")
        if not s:
            continue
        for cov in SETTLEMENT_KEYS:
            if cov in s:
                out["basis"][cov] = s[cov]
                out["clauses"][cov] = s["clause"]
                if s.get("holdback_clause"):
                    out["holdback"][cov] = (s["holdback_clause"], s.get("complete_within_days"))
        for k in ("acv_items", "insurance_to_value", "small_loss"):
            if s.get(k):
                out[k] = s[k]
    return out
