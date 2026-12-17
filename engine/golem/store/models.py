"""The rows the store holds, as plain dataclasses.

A claim keeps its rich nested shape (facts, policy, estimate, events, answer) in `data`, a JSON
blob, with the few fields the queue and lists need lifted into columns. Documents are the claim's
`.txt` files. A decision is one row of the audit trail, carrying the hash-chain fields so the chain
can be verified from the store the way it was from the JSONL log.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Tenant:
    """An adjusting firm or TPA. Every other row belongs to exactly one tenant."""
    id: str
    name: str
    created_at: str


@dataclass
class Claim:
    tenant_id: str
    claim_id: str
    state: str
    line: str
    peril: str
    summary: str
    documents_dir: str | None
    data: dict = field(default_factory=dict)   # the full claim: facts, policy, estimate, ...
    created_at: str = ""


@dataclass
class Document:
    tenant_id: str
    claim_id: str
    name: str
    content: str
    byte_size: int
    created_at: str = ""


@dataclass
class Usage:
    """One model call's token usage and estimated cost, for a tenant's usage ledger. Token counts
    are exact; `cost_usd` is an estimate from the configured per-model price (see golem/usage.py)."""
    tenant_id: str
    seq: int
    claim_id: str | None
    provider: str
    model: str
    operation: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: Decimal
    priced: bool
    at: str


@dataclass
class Decision:
    """One decision in the audit trail. `seq` runs per tenant; `prev_hash`/`entry_hash` chain the
    entries so a later edit to any row breaks the chain from that point on."""
    tenant_id: str
    seq: int
    claim_id: str
    actor: str
    action: str                 # "approve" | "edit"
    recommended: dict
    final: dict
    is_correction: bool
    reason: str
    at: str
    prev_hash: str
    entry_hash: str
