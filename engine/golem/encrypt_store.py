"""Encrypt existing stored document text at rest.

Turning on `GOLEM_ENCRYPTION_KEY` encrypts *new* document text; the rows already in the store stay as
they were until this runs. It re-writes any plaintext document row as ciphertext under the current
key (rows already encrypted under that key are left alone). Reads keep working throughout — the store
decrypts transparently. Run once after setting the key:

    GOLEM_ENCRYPTION_KEY=<key> python -m golem.encrypt_store     # or: golem-encrypt

Back up the database first, and keep the key safe — without it the encrypted text can't be read.
"""

from __future__ import annotations

import argparse

from golem import crypto
from golem.cli import cli_entry
from golem.errors import ConfigError
from golem.store import Store


@cli_entry
def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(
        description="Encrypt existing stored document text at rest under GOLEM_ENCRYPTION_KEY.",
    ).parse_args(argv)

    if not crypto.enabled():
        raise ConfigError("Set GOLEM_ENCRYPTION_KEY first (generate one with: python -m golem.crypto).")

    store = Store.open()
    try:
        changed = store.reencrypt_documents()
    finally:
        store.close()

    print(f"Encrypted {changed} document(s) at rest." if changed
          else "Nothing to do: no documents, or all already encrypted at rest.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
