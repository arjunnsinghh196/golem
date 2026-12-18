"""Show amounts in the policy's own currency.

The engine works in plain decimals and writes its explanations with "$". A form map names its
currency (`currency: INR` for an Indian policy); text for such a claim goes through `localize`,
which swaps the symbol and regroups the digits the local way: $1,234,567.00 becomes
₹12,34,567.00 (Indian grouping: lakh and crore). Amounts never change, only how they read.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

SYMBOLS = {"USD": "$", "INR": "₹"}

_DOLLAR = re.compile(r"\$(-?\d[\d,]*(?:\.\d+)?)")
_GROUPED = re.compile(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+)(\.\d+)?(?![\d,])")


def indian_grouping(digits: str) -> str:
    """'1234567' -> '12,34,567': the last three digits, then pairs."""
    neg = digits.startswith("-")
    d = digits.lstrip("-")
    if len(d) <= 3:
        return ("-" if neg else "") + d
    head, tail = d[:-3], d[-3:]
    pairs: list[str] = []
    while len(head) > 2:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    if head:
        pairs.insert(0, head)
    return ("-" if neg else "") + ",".join(pairs + [tail])


def _regroup(number: str) -> str:
    whole, dot, frac = number.partition(".")
    return indian_grouping(whole.replace(",", "")) + (dot + frac if dot else "")


def localize(text: str, currency: str | None) -> str:
    """Rewrite '$' amounts (and any comma-grouped figure) for the currency; USD is unchanged."""
    if not currency or currency == "USD" or not text:
        return text
    if currency != "INR":
        raise ValueError(f"unknown currency {currency!r}")
    text = _DOLLAR.sub(lambda m: "₹" + _regroup(m.group(1)), text)
    return _GROUPED.sub(lambda m: _regroup(m.group(1)) + (m.group(2) or ""), text)


def convert(amount, rate) -> Decimal:
    """An amount in a foreign currency, in dollars at `rate` units to the dollar, to the cent."""
    return (Decimal(str(amount)) / Decimal(str(rate))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


_RUPEES = re.compile(r"₹(\d[\d,]*(?:\.\d+)?)")


def text_to_usd(text: str, rate) -> str:
    """Every ₹ amount in `text` restated in dollars at `rate` (₹ per $): ₹1,60,000.00 -> $1,736.49."""
    return _RUPEES.sub(lambda m: f"${convert(m.group(1).replace(',', ''), rate):,}", text)


def fmt(amount: Decimal | float | int, currency: str | None = "USD") -> str:
    return localize(f"${Decimal(str(amount)):,.2f}", currency)
