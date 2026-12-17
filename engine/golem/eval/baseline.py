"""The "paste it into ChatGPT" baseline (Achievement 3, plan.md s.5).

The same model and the same documents as Golem, but a plain prompt: no rules engine, no clause
map, no quote check. If a frontier model does as well this way, Golem has no product. This module
asks the model for a coverage decision as strict JSON so the harness can score it the same way it
scores Golem.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from golem.config import get_settings
from golem.errors import GroqError
from golem.reason.facts import groq_post

# The decision vocabulary the practice-claim answer section uses (see data/claims/TEMPLATE.yaml).
GOLD_DECISIONS = ("pay", "pay_in_part", "deny", "reserve_rights", "need_more_info")

BASELINE_SYSTEM = (
    "You are an experienced US homeowners property claims adjuster working a Texas or Florida "
    "property claim. Read the claim documents and decide coverage, using only the documents and "
    "general insurance knowledge. Return STRICT JSON with exactly these keys: "
    '{"decision": one of ["pay","pay_in_part","deny","reserve_rights","need_more_info"], '
    '"escalate": a boolean (true if a senior adjuster must decide this, e.g. the facts are '
    'ambiguous or the call is outside a junior\'s authority), '
    '"clauses": an array of the policy clauses you relied on, each as a short string}. '
    "Do not add any other keys or any text outside the JSON."
)

# The engine cites clauses by address, e.g. I.perils.3.b or DEF.13.
_ADDRESS = re.compile(r"[A-Z]+(?:\.[A-Za-z0-9()]+)+")


@dataclass
class Prediction:
    """One system's answer on one claim. Shared by the baseline and the Golem side so the scorer
    treats them identically."""
    decision: str = ""                                   # one of GOLD_DECISIONS, or "" if unusable
    escalate: bool = False
    clause_ids: list[str] = field(default_factory=list)  # engine-style clause addresses
    clauses: list[str] = field(default_factory=list)     # free-text citations (baseline only)
    source: str = ""                                     # "baseline" | "golem"
    error: str = ""                                      # set if the answer couldn't be produced


def baseline_request(documents: dict[str, str], form_id: str) -> dict:
    docs = "\n\n".join(f'<document name="{n}">\n{t}\n</document>' for n, t in documents.items())
    user = f"Policy form: {form_id or 'unknown'}\n\n{docs}\n\nDecide coverage for this claim."
    return {
        "model": get_settings().groq_model,
        "messages": [
            {"role": "system", "content": BASELINE_SYSTEM},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
        "reasoning_effort": "high",
        "max_completion_tokens": 4000,
        "temperature": 0,
    }


def parse_baseline(data: dict) -> Prediction:
    choice = (data.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "length":
        return Prediction(source="baseline", error="model response was cut off")
    content = (choice.get("message") or {}).get("content") or ""
    try:
        obj = json.loads(content)
    except json.JSONDecodeError:
        return Prediction(source="baseline", error="model did not return JSON")
    if not isinstance(obj, dict):
        return Prediction(source="baseline", error="model JSON was not an object")
    decision = str(obj.get("decision", "")).strip()
    clauses = [str(c) for c in (obj.get("clauses") or []) if str(c).strip()]
    return Prediction(
        decision=decision if decision in GOLD_DECISIONS else "",
        escalate=bool(obj.get("escalate", False)),
        clauses=clauses,
        clause_ids=sorted({m.group(0) for c in clauses for m in [_ADDRESS.search(c)] if m}),
        source="baseline",
    )


def run_baseline(documents: dict[str, str], form_id: str, post=groq_post) -> Prediction:
    """Ask the plain-prompt baseline for a decision. `post` is injectable for tests."""
    try:
        data = post(baseline_request(documents, form_id))
    except GroqError as e:
        return Prediction(source="baseline", error=str(e))
    return parse_baseline(data)
