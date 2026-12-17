"""Data retention: delete stored claim-document text older than the retention window.

The store is the system of record; this removes document *content* past its window from every tenant,
records each deletion in that tenant's tamper-evident audit trail (so the trail shows what became of
the data, not only who decided what), and cleans the local provenance copies alongside it. The claim
and its decision history stay. Run on a schedule:

    GOLEM_RETENTION_DAYS=90 python -m golem.retention        # or the installed `golem-retention`

With no window set it does nothing. `--dry-run` reports what would be removed without deleting.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path

from golem.cli import cli_entry
from golem.config import DEFAULT_UPLOADS_DIR, get_settings
from golem.errors import ConfigError
from golem.log import get_logger
from golem.store import Store

log = get_logger(__name__)


def cutoff_iso(days: int, now: datetime | None = None) -> str:
    """The ISO instant `days` before `now` (UTC), matching the store's created_at format."""
    now = now or datetime.now(UTC)
    return (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _remove_upload_files(uploads_root: Path, tenant_id: str, claim_id: str, names: list[str]) -> None:
    folder = uploads_root / tenant_id / claim_id
    for name in names:
        try:
            (folder / name).unlink(missing_ok=True)
        except OSError as e:
            log.warning("could not remove upload copy %s: %s", folder / name, e)
    try:
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    except OSError:
        pass


def purge(store: Store, days: int, *, now: datetime | None = None, actor: str = "retention",
          uploads_root: Path | None = None, dry_run: bool = False) -> dict[str, dict[str, list[str]]]:
    """Delete document content older than `days` from every tenant. Returns {tenant: {claim: [names]}}
    of what was removed (or would be, when dry_run). Records a `purge_documents` audit event per claim."""
    cutoff = cutoff_iso(days, now)
    uploads_root = uploads_root or DEFAULT_UPLOADS_DIR
    summary: dict[str, dict[str, list[str]]] = {}
    for tenant in store.tenants():
        t = store.tenant(tenant.id)
        if dry_run:
            found = t.documents_before(cutoff)
            if found:
                summary[tenant.id] = found
            continue
        purged = t.purge_documents_before(cutoff)
        for claim_id, names in purged.items():
            t.record_event(claim_id, actor=actor, action="purge_documents",
                           detail={"documents": names, "cutoff": cutoff, "days": days},
                           reason=f"retention policy: older than {days} days")
            _remove_upload_files(uploads_root, tenant.id, claim_id, names)
        if purged:
            summary[tenant.id] = purged
    return summary


def _count(summary: dict[str, dict[str, list[str]]]) -> int:
    return sum(len(names) for claims in summary.values() for names in claims.values())


@cli_entry
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Delete stored claim documents older than the retention window.")
    p.add_argument("--days", type=int, default=None,
                   help="override GOLEM_RETENTION_DAYS")
    p.add_argument("--dry-run", action="store_true", help="report what would be removed, delete nothing")
    args = p.parse_args(argv)

    days = args.days if args.days is not None else get_settings().retention_days
    if not days or days <= 0:
        raise ConfigError("Set GOLEM_RETENTION_DAYS (or pass --days N) to a positive number of days.")

    store = Store.open()
    try:
        summary = purge(store, days, dry_run=args.dry_run)
    finally:
        store.close()

    verb = "would remove" if args.dry_run else "removed"
    n = _count(summary)
    if n == 0:
        print(f"Nothing older than {days} days.")
        return 0
    print(f"{verb} {n} document(s) older than {days} days:")
    for tenant_id, claims in summary.items():
        for claim_id, names in claims.items():
            print(f"  {tenant_id}/{claim_id}: {', '.join(names)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
