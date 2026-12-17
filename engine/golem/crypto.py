"""Encryption of stored document text at rest.

The store calls `encrypt_text` on the way in and `decrypt_text` on the way out. Both are no-ops until
`GOLEM_ENCRYPTION_KEY` is set, so the feature is opt-in and the engine runs without the `cryptography`
package until you turn it on. Encrypted values carry a version prefix, so a store can hold a mix of
plaintext (pre-encryption) and encrypted rows and read both — `decrypt_text` returns anything without
the prefix unchanged.

    GOLEM_ENCRYPTION_KEY=<32-byte key, base64url or hex>    # generate: python -m golem.crypto

AES-256-GCM (authenticated): a tampered ciphertext fails to decrypt rather than returning garbage.
Losing the key means losing the data it protects — store it in a secret manager, not in the repo.
"""

from __future__ import annotations

import base64
import binascii
import os

from golem.config import get_settings
from golem.errors import ConfigError, StoreError

TOKEN_PREFIX = "enc:v1:"
NONCE_BYTES = 12
KEY_BYTES = 32


def _b64decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))   # tolerate missing padding


def _load_key() -> bytes | None:
    """The configured key as 32 raw bytes, or None when encryption is off. Raises on a malformed key."""
    raw = get_settings().encryption_key
    if not raw:
        return None
    raw = raw.strip()
    for decode in (_b64decode, bytes.fromhex):
        try:
            key = decode(raw)
        except (binascii.Error, ValueError):
            continue
        if len(key) == KEY_BYTES:
            return key
    raise ConfigError("GOLEM_ENCRYPTION_KEY must be a 32-byte key (base64url or hex). "
                      "Generate one with: python -m golem.crypto")


def enabled() -> bool:
    """True when a key is configured (then new document text is encrypted at rest)."""
    return _load_key() is not None


def is_encrypted(value: str) -> bool:
    return value.startswith(TOKEN_PREFIX)


def _aesgcm(key: bytes):
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ModuleNotFoundError:
        raise ConfigError("Encryption at rest needs the 'cryptography' package: "
                          "pip install 'golem-engine[crypto]'") from None
    return AESGCM(key)


def encrypt_text(plaintext: str) -> str:
    """Encrypt to a prefixed token. Returns `plaintext` unchanged when encryption is off."""
    key = _load_key()
    if key is None:
        return plaintext
    nonce = os.urandom(NONCE_BYTES)
    blob = nonce + _aesgcm(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return TOKEN_PREFIX + base64.urlsafe_b64encode(blob).decode("ascii")


def decrypt_text(value: str) -> str:
    """Decrypt a token from `encrypt_text`. A value without the prefix (plaintext/legacy) is returned
    as-is. Raises if the key is missing or wrong."""
    if not is_encrypted(value):
        return value
    key = _load_key()
    if key is None:
        raise ConfigError("This data is encrypted; set GOLEM_ENCRYPTION_KEY to read it.")
    try:
        blob = _b64decode(value[len(TOKEN_PREFIX):])
        return _aesgcm(key).decrypt(blob[:NONCE_BYTES], blob[NONCE_BYTES:], None).decode("utf-8")
    except ConfigError:
        raise
    except Exception:
        raise StoreError("Could not decrypt stored data (wrong GOLEM_ENCRYPTION_KEY?).") from None


def new_key() -> str:
    """A fresh random key as a base64url string, ready for GOLEM_ENCRYPTION_KEY."""
    return base64.urlsafe_b64encode(os.urandom(KEY_BYTES)).decode("ascii")


def main(argv: list[str] | None = None) -> int:
    """Print a fresh key. `python -m golem.crypto`."""
    print(new_key())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
