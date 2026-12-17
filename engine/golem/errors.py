"""The exceptions the engine raises on purpose.

One base (`GolemError`) so a caller — a CLI, the web API, a future worker — can catch everything the
engine throws deliberately and decide how to show it, without swallowing real bugs. Library code
raises these instead of `SystemExit`: `SystemExit` belongs at a program's edge (a CLI's `main`), not
inside a function the API also calls, where it would tear down the server.
"""

from __future__ import annotations


class GolemError(Exception):
    """Base for every error the engine raises deliberately."""


class ConfigError(GolemError):
    """Missing or invalid configuration: an API key, a provider name, an optional package."""


class DataError(GolemError):
    """A claim or policy-form file is missing something it needs, or is malformed."""


class ProviderError(GolemError):
    """A model-provider call failed (network, HTTP error, unusable response)."""


class StoreError(GolemError):
    """The data store couldn't do what was asked: an unknown tenant, a broken chain, a bad URL."""


class ExtractionError(ProviderError):
    """Reading facts from a claim's documents failed."""


class GroqError(ExtractionError):
    """Groq returned a non-200 response."""

    def __init__(self, status: int, detail: str):
        super().__init__(f"Groq returned HTTP {status}: {detail}")
        self.status = status
