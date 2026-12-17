"""The tamper-evident audit chain, as a standalone algorithm — no database.

Every entry is hashed over its canonical JSON (keys sorted) together with the previous entry's hash,
so altering any past entry breaks its own hash and every hash after it. The algorithm lives here, on
its own, so an exported trail can be re-verified by anyone who has the entries and this code — they
need no access to the store. The store builds the live chain on top of these functions.

An entry is a dict with these fields (plus the `entry_hash` the chain stamped on it):

    seq, at, claim_id, actor, action, recommended, final, is_correction, reason, prev_hash
"""

from __future__ import annotations

import hashlib
import json

GENESIS = "0" * 64

# The fields that are hashed, in the order they were first chained. `entry_hash` is derived from
# these, never part of the body it signs.
HASHED_FIELDS = ("seq", "at", "claim_id", "actor", "action", "recommended", "final",
                 "is_correction", "reason", "prev_hash")


def canonical(entry: dict) -> str:
    """One deterministic line for the hashed fields, so the chain can be recomputed exactly."""
    return json.dumps({k: entry[k] for k in HASHED_FIELDS},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def entry_hash(entry: dict) -> str:
    """The hash an entry's contents commit to."""
    return hashlib.sha256(canonical(entry).encode("utf-8")).hexdigest()


def verify_entries(entries: list[dict], genesis: str = GENESIS) -> list[str]:
    """Recompute the chain from the entries alone. Empty list means intact; otherwise one message per
    break. Works on live rows or on an exported trail — the entries carry everything it needs."""
    problems: list[str] = []
    prev: str | None = genesis
    for i, e in enumerate(entries):
        seq = e.get("seq")
        if seq != i + 1:
            problems.append(f"seq {seq}: out of order, expected {i + 1}")
        if e.get("prev_hash") != prev:
            problems.append(f"seq {seq}: prev_hash does not match the entry before it")
        recomputed: str | None
        try:
            recomputed = entry_hash(e)
        except KeyError as missing:
            problems.append(f"seq {seq}: missing field {missing}")
            recomputed = None
        if recomputed is not None and recomputed != e.get("entry_hash"):
            problems.append(f"seq {seq}: entry_hash does not match its contents (row altered)")
        prev = e.get("entry_hash")
    return problems
