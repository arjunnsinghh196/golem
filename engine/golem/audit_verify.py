"""Verify the tamper-evident audit chain — the live trail in the store, or an exported trail file.

    python -m golem.audit_verify                       # every tenant's live chain
    python -m golem.audit_verify --file trail.json     # an exported trail (from /api/audit/export)

Exits non-zero if any chain is broken, so a scheduled run surfaces tampering. The file form needs no
store and no key: the exported entries carry everything the algorithm (golem/auditlog.py) checks.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from golem import auditlog
from golem.cli import cli_entry
from golem.errors import DataError
from golem.store import Store


def _report(label: str, count: int, problems: list[str]) -> int:
    if problems:
        print(f"BROKEN: {label} ({count} entr{'y' if count == 1 else 'ies'})")
        for p in problems:
            print(f"  {p}")
        return 1
    print(f"OK: {label} ({count} entr{'y' if count == 1 else 'ies'}) verified.")
    return 0


@cli_entry
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Verify the tamper-evident audit chain.")
    p.add_argument("--file", type=Path,
                   help="verify an exported trail (JSON) instead of the live store")
    args = p.parse_args(argv)

    if args.file is not None:
        try:
            doc = json.loads(args.file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise DataError(f"Could not read {args.file}: {e}") from None
        entries = doc.get("entries", [])
        problems = auditlog.verify_entries(entries, doc.get("genesis", auditlog.GENESIS))
        return _report(doc.get("tenant", str(args.file)), len(entries), problems)

    store = Store.open()
    try:
        broken = store.verify_all()
        tenants = store.tenants()
    finally:
        store.close()
    if broken:
        rc = 0
        for tenant_id, problems in broken.items():
            rc |= _report(tenant_id, len(problems), problems)
        return rc
    print(f"OK: {len(tenants)} tenant chain(s) verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
