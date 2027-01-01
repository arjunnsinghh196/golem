"""One place that reads the environment, with every setting and its default documented here.

Nothing else in the engine should call `os.environ` for configuration — it calls `get_settings()`.
Settings are read fresh each call (the object is cheap), so a process that changes the environment,
or a test that patches it, always sees the current values.

Environment variables
----------------------
  GOLEM_LLM             default model provider: "groq" or "anthropic" (else inferred from the keys)
  GROQ_API_KEY          key for Groq (open models)
  GOLEM_GROQ_MODEL      Groq model id (default: openai/gpt-oss-120b)
  GOLEM_GROQ_URL        Groq chat-completions endpoint (default: api.groq.com ...)
  GOLEM_GROQ_MAX_RETRIES   429 retries before giving up (default: 5)
  GOLEM_GROQ_MAX_WAIT      longest wait, in seconds, for one retry (default: 65)
  ANTHROPIC_API_KEY     key for Claude
  GOLEM_ANTHROPIC_MODEL Claude model id (default: claude-opus-5-5)
  GOLEM_LOG_LEVEL       DEBUG | INFO | WARNING | ERROR (default: INFO)
  GOLEM_LOG_FORMAT      "text" or "json" (default: text)
  GOLEM_AUDIT_LOG       path to the decision log (default: <engine>/data/audit/decisions.jsonl)
  GOLEM_DATABASE_URL    data store, sqlite:///<path> or sqlite:///:memory: (default: <engine>/data/golem.db)
  GOLEM_TENANT          the tenant the workbench serves in dev mode, when no API keys are set (default: practice)
  GOLEM_API_KEYS        workbench API keys, "key1:tenantA,key2:tenantB". Each key scopes a request to
                        its tenant. Unset => dev mode: the API is open and serves GOLEM_TENANT only.
  GOLEM_WEB_DIST        folder of the built frontend to serve alongside the API (default:
                        <engine>/web/dist). The API serves it when that folder has an index.html.
  GOLEM_RETENTION_DAYS  delete stored claim document text older than this many days when the
                        retention tool runs (golem-retention). Unset or 0 => keep indefinitely.
  GOLEM_ENCRYPTION_KEY  32-byte key (base64url or hex) to encrypt stored document text at rest.
                        Unset => stored as plaintext. Generate one with: python -m golem.crypto
  GOLEM_DISPLAY_CURRENCY  the currency the workbench shows money in: USD (default) converts a rupee
                        claim's amounts to dollars; "native" shows each claim in its policy's currency.
  GOLEM_INR_PER_USD     rupees to the dollar for that conversion (default 92.14, the FBIL/RBI
                        reference rate of 17 Dec 2026). GOLEM_FX_DATE names the rate's date.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from golem.errors import ConfigError

# engine/ — the repo subtree the CLIs run from; data/ and the default audit log live under it.
ENGINE_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
DEFAULT_AUDIT_LOG = ENGINE_ROOT / "data" / "audit" / "decisions.jsonl"
DEFAULT_DATABASE_URL = f"sqlite:///{(ENGINE_ROOT / 'data' / 'golem.db').as_posix()}"
# Local copies of uploaded claim documents (gitignored). The store is the system of record; these
# are kept for provenance, and the retention/erasure paths clean them alongside the store rows.
DEFAULT_UPLOADS_DIR = ENGINE_ROOT / "data" / "claims" / "uploads"


def _parse_api_keys(raw: str | None) -> dict[str, str]:
    """Parse GOLEM_API_KEYS ("key1:tenantA,key2:tenantB") into {key: tenant}. Empty => {}.
    A malformed entry is a configuration error, not something to guess at."""
    out: dict[str, str] = {}
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        key, sep, tenant = part.partition(":")
        key, tenant = key.strip(), tenant.strip()
        if not sep or not key or not tenant:
            raise ConfigError(f"GOLEM_API_KEYS entry {part!r} must be 'key:tenant'")
        out[key] = tenant
    return out


@dataclass(frozen=True)
class Settings:
    llm_provider: str | None
    groq_api_key: str | None
    groq_model: str
    groq_url: str
    groq_max_retries: int
    groq_max_wait: float
    anthropic_api_key: str | None
    anthropic_model: str
    log_level: str
    log_format: str
    audit_log: Path
    database_url: str
    tenant: str
    api_keys: dict[str, str]
    web_dist: str | None
    retention_days: int | None
    encryption_key: str | None
    display_currency: str = "USD"
    inr_per_usd: float = 92.14
    fx_date: str = "2026-12-17"
    seed_extra_claims: bool = True

    @property
    def auth_enabled(self) -> bool:
        """True when API keys are configured; then the workbench requires one on every request."""
        return bool(self.api_keys)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        e = os.environ if env is None else env

        def s(key: str, default: str | None = None) -> str | None:
            v = e.get(key)
            return v if v not in (None, "") else default

        def num(key: str, default: str, cast):
            raw = s(key, default)
            try:
                return cast(raw)
            except (TypeError, ValueError):
                raise ConfigError(f"{key} must be a number, got {raw!r}") from None

        return cls(
            llm_provider=s("GOLEM_LLM"),
            groq_api_key=s("GROQ_API_KEY"),
            groq_model=s("GOLEM_GROQ_MODEL") or DEFAULT_GROQ_MODEL,
            groq_url=s("GOLEM_GROQ_URL") or DEFAULT_GROQ_URL,
            groq_max_retries=num("GOLEM_GROQ_MAX_RETRIES", "5", int),
            groq_max_wait=num("GOLEM_GROQ_MAX_WAIT", "65", float),
            anthropic_api_key=s("ANTHROPIC_API_KEY"),
            anthropic_model=s("GOLEM_ANTHROPIC_MODEL") or DEFAULT_ANTHROPIC_MODEL,
            log_level=(s("GOLEM_LOG_LEVEL", "INFO") or "INFO").upper(),
            log_format=(s("GOLEM_LOG_FORMAT", "text") or "text").lower(),
            audit_log=Path(s("GOLEM_AUDIT_LOG", str(DEFAULT_AUDIT_LOG)) or DEFAULT_AUDIT_LOG),
            database_url=s("GOLEM_DATABASE_URL") or DEFAULT_DATABASE_URL,
            tenant=s("GOLEM_TENANT") or "practice",
            api_keys=_parse_api_keys(s("GOLEM_API_KEYS")),
            web_dist=s("GOLEM_WEB_DIST"),
            retention_days=(lambda n: n if n and n > 0 else None)(num("GOLEM_RETENTION_DAYS", "0", int)),
            encryption_key=s("GOLEM_ENCRYPTION_KEY"),
            display_currency=(s("GOLEM_DISPLAY_CURRENCY", "USD") or "USD").upper(),
            inr_per_usd=num("GOLEM_INR_PER_USD", "92.14", float),
            fx_date=s("GOLEM_FX_DATE", "2026-12-17") or "2026-12-17",
            seed_extra_claims=(s("GOLEM_SEED_EXTRA_CLAIMS", "1") or "1") not in ("0", "false", "no"),
        )


def get_settings() -> Settings:
    """The current settings, read fresh from the environment."""
    return Settings.from_env()
