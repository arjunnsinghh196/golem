"""Track what the model calls cost: tokens in, tokens out, and an estimated dollar figure.

Token counts are exact — they come straight from the provider's response. The dollar figure is an
**estimate**: it multiplies the tokens by a per-model price that the operator can set. Prices move, so
`PRICES` ships best-effort defaults clearly marked as estimates; override them with `set_price()` (or
by editing the table) to match your contract.

The model calls live deep in `golem/reason/facts.py`, which knows nothing about tenants or the data
store. So capture is decoupled: a caller opens a `collect()` context, the extract code calls
`record(...)` as it gets each response, and the caller reads the records back and does what it likes
with them (the workbench persists them to the tenant's usage ledger). With no active collector —
a CLI run, say — `record()` just logs.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from golem.log import get_logger

log = get_logger(__name__)

MICRODOLLAR = Decimal("0.000001")

# Estimated price per MILLION tokens, (input, output), in US dollars. These move often and vary by
# tier — treat them as a starting point and override with set_price() to match your own pricing.
PRICES: dict[str, tuple[Decimal, Decimal]] = {
    "openai/gpt-oss-120b": (Decimal("0.15"), Decimal("0.60")),   # Groq open model (estimate)
    "claude-opus-5-5": (Decimal("5.00"), Decimal("25.00")),      # Anthropic (estimate)
}


def set_price(model: str, input_per_mtok: str | Decimal, output_per_mtok: str | Decimal) -> None:
    """Set the estimated price (US$ per million tokens) for a model."""
    PRICES[model] = (Decimal(str(input_per_mtok)), Decimal(str(output_per_mtok)))


def is_priced(model: str) -> bool:
    return model in PRICES


def cost_of(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
    """Estimated US$ for a call. Decimal(0) for a model with no price set (tokens are still tracked)."""
    price = PRICES.get(model)
    if price is None:
        return Decimal(0)
    in_rate, out_rate = price
    dollars = (Decimal(prompt_tokens) * in_rate + Decimal(completion_tokens) * out_rate) / Decimal(1_000_000)
    return dollars.quantize(MICRODOLLAR, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class UsageRecord:
    provider: str
    model: str
    operation: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: Decimal          # estimated
    priced: bool               # False when no price was set for the model
    at: str


_collector: ContextVar[list[UsageRecord] | None] = ContextVar("golem_usage_collector", default=None)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def record(provider: str, model: str, prompt_tokens: int, completion_tokens: int,
           operation: str = "extract") -> UsageRecord:
    """Note one model call. Added to the active collector if there is one; always logged."""
    prompt_tokens = int(prompt_tokens or 0)
    completion_tokens = int(completion_tokens or 0)
    rec = UsageRecord(
        provider=provider, model=model, operation=operation,
        prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
        cost_usd=cost_of(model, prompt_tokens, completion_tokens),
        priced=is_priced(model), at=_now(),
    )
    sink = _collector.get()
    if sink is not None:
        sink.append(rec)
    log.info("model usage: %s %s %s in=%d out=%d est_cost=$%s%s", operation, provider, model,
             rec.prompt_tokens, rec.completion_tokens, rec.cost_usd, "" if rec.priced else " (unpriced)")
    return rec


@contextlib.contextmanager
def collect() -> Iterator[list[UsageRecord]]:
    """Collect every `record(...)` made inside the block into the yielded list."""
    records: list[UsageRecord] = []
    token = _collector.set(records)
    try:
        yield records
    finally:
        _collector.reset(token)
