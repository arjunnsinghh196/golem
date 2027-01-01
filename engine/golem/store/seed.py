"""Load the practice claims (and their documents) from YAML into the store.

YAML stays the seed: the example claims in `data/claims/examples/` are the source of truth for the
practice corpus, and this reads them into a tenant so the app and engine can run off the store. It
is idempotent — a claim already there is replaced, not duplicated — so you can re-seed after editing
a YAML file.

    python -m golem.store --seed                 # into the default sqlite db, tenant "practice"
    python -m golem.store --seed --tenant acme --name "Acme Adjusting"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from golem.cli import cli_entry
from golem.config import ENGINE_ROOT
from golem.log import get_logger
from golem.store import Store

log = get_logger(__name__)

EXAMPLES_DIR = ENGINE_ROOT / "data" / "claims" / "examples"
DEFAULT_TENANT = "practice"
DEFAULT_TENANT_NAME = "Practice firm"


def _load_documents(claims_root: Path, documents_dir: str | None) -> dict[str, str]:
    if not documents_dir:
        return {}
    folder = claims_root / documents_dir
    if not folder.is_dir():
        return {}
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.txt"))}


def seed_examples(store: Store, *, claims_dir: Path | None = None, tenant_id: str = DEFAULT_TENANT,
                  tenant_name: str = DEFAULT_TENANT_NAME, with_documents: bool = True,
                  collection: str | None = None) -> dict:
    """Import every example claim into `tenant_id`, creating the tenant if needed. `collection` tags
    each claim (examples / practice / grounded / india) so the picker can group them. Returns counts."""
    examples = claims_dir or EXAMPLES_DIR
    if store.get_tenant(tenant_id) is None:
        store.create_tenant(tenant_id, tenant_name)
    t = store.tenant(tenant_id)

    claims = docs = 0
    for path in sorted(examples.glob("*.yaml")):
        try:
            claim = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            log.warning("skipping %s: not valid YAML", path.name)
            continue
        claim_id = str(claim.get("id", path.stem))
        policy = claim.get("policy") or {}
        documents_dir = claim.get("documents_dir")
        t.put_claim(
            claim_id,
            state=str(claim.get("state", "")).upper(),
            line=str(claim.get("line", "")),
            peril=str(claim.get("peril", "")),
            summary=str(claim.get("summary", "")).strip(),
            documents_dir=documents_dir,
            data={**claim, "policy": policy, "collection": collection or claim.get("collection")},
        )
        claims += 1
        if with_documents:
            loaded = _load_documents(path.parent, documents_dir)   # dirs sit next to the claim file
            t.put_documents(claim_id, loaded)
            docs += len(loaded)

    log.info("seeded tenant %s: %d claim(s), %d document(s)", tenant_id, claims, docs)
    return {"tenant": tenant_id, "claims": claims, "documents": docs}


@cli_entry
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Initialize the data store and seed the practice claims.")
    p.add_argument("--seed", action="store_true", help="import the example claims from YAML")
    p.add_argument("--url", help="database URL (default: GOLEM_DATABASE_URL)")
    p.add_argument("--tenant", default=DEFAULT_TENANT, help=f"tenant id (default: {DEFAULT_TENANT})")
    p.add_argument("--name", default=DEFAULT_TENANT_NAME, help="tenant display name")
    p.add_argument("--no-documents", action="store_true", help="seed claims only, not their documents")
    args = p.parse_args(argv)

    store = Store.open(args.url)
    try:
        if args.seed:
            counts = seed_examples(store, tenant_id=args.tenant, tenant_name=args.name,
                                   with_documents=not args.no_documents)
            print(f"Seeded tenant {counts['tenant']!r}: "
                  f"{counts['claims']} claim(s), {counts['documents']} document(s).")
        else:
            print(f"Store ready ({len(store.tenants())} tenant(s)). Use --seed to import the practice claims.")
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
