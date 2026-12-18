"""Encryption of stored text at rest: round-trip, the off (passthrough) path, legacy plaintext, and
the failure modes (missing key, wrong key, malformed key)."""

import importlib.util
import os
import unittest

from golem import crypto
from golem.errors import ConfigError, StoreError

KEY = crypto.new_key()
OTHER = crypto.new_key()

# AES-GCM needs the optional `cryptography` package; the off/passthrough and
# malformed-key paths below are pure-stdlib and run without it.
needs_crypto = unittest.skipUnless(
    importlib.util.find_spec("cryptography") is not None,
    "cryptography is not installed; pip install '.[crypto]'",
)


class Crypto(unittest.TestCase):
    def setUp(self):
        self._prev = os.environ.get("GOLEM_ENCRYPTION_KEY")

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("GOLEM_ENCRYPTION_KEY", None)
        else:
            os.environ["GOLEM_ENCRYPTION_KEY"] = self._prev

    def _on(self, key=KEY):
        os.environ["GOLEM_ENCRYPTION_KEY"] = key

    def _off(self):
        os.environ.pop("GOLEM_ENCRYPTION_KEY", None)

    def test_off_is_passthrough(self):
        self._off()
        self.assertFalse(crypto.enabled())
        self.assertEqual(crypto.encrypt_text("hello"), "hello")
        self.assertEqual(crypto.decrypt_text("hello"), "hello")

    @needs_crypto
    def test_round_trip(self):
        self._on()
        self.assertTrue(crypto.enabled())
        token = crypto.encrypt_text("supply line burst under the sink")
        self.assertTrue(crypto.is_encrypted(token))
        self.assertNotIn("supply line", token)
        self.assertEqual(crypto.decrypt_text(token), "supply line burst under the sink")

    @needs_crypto
    def test_two_encryptions_differ_but_both_decrypt(self):
        self._on()
        a, b = crypto.encrypt_text("same text"), crypto.encrypt_text("same text")
        self.assertNotEqual(a, b)                       # random nonce
        self.assertEqual(crypto.decrypt_text(a), "same text")
        self.assertEqual(crypto.decrypt_text(b), "same text")

    def test_plaintext_is_returned_unchanged_even_with_a_key(self):
        self._on()
        self.assertEqual(crypto.decrypt_text("legacy plaintext row"), "legacy plaintext row")

    @needs_crypto
    def test_hex_key_is_accepted(self):
        self._on(os.urandom(32).hex())              # 64 hex chars = 32 bytes
        token = crypto.encrypt_text("x")
        self.assertEqual(crypto.decrypt_text(token), "x")

    @needs_crypto
    def test_missing_key_cannot_read_encrypted(self):
        self._on()
        token = crypto.encrypt_text("secret")
        self._off()
        with self.assertRaises(ConfigError):
            crypto.decrypt_text(token)

    @needs_crypto
    def test_wrong_key_fails_loudly(self):
        self._on()
        token = crypto.encrypt_text("secret")
        self._on(OTHER)
        with self.assertRaises(StoreError):
            crypto.decrypt_text(token)

    def test_malformed_key_is_a_config_error(self):
        self._on("not-a-valid-key")
        with self.assertRaises(ConfigError):
            crypto.enabled()


if __name__ == "__main__":
    unittest.main()
