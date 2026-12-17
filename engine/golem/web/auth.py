"""API-key authentication and per-request tenant resolution for the workbench API.

Two modes, decided by configuration (`GOLEM_API_KEYS`):

- **Authenticated.** Keys are configured, each mapped to a tenant. Every request must present its key
  (``Authorization: Bearer <key>`` or ``X-API-Key: <key>``); the request is then scoped to that key's
  tenant, and the data store's tenant isolation keeps one firm's claims and decisions from another's.
  An unknown or missing key is a 401.
- **Dev (open).** No keys configured. The API is open and serves the single `GOLEM_TENANT`, for local
  development and the example workbench. Production must set `GOLEM_API_KEYS`; `/api/health` reports
  which mode is live so a misconfigured deployment is visible.

Keys are compared in constant time so a near-miss can't be found by timing the response.
"""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from golem.config import Settings, get_settings

_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


def _present_key(authorization: str | None, x_api_key: str | None) -> str | None:
    """The key the caller offered: a Bearer token, or the X-API-Key header. None if neither."""
    if authorization:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    if x_api_key and x_api_key.strip():
        return x_api_key.strip()
    return None


def _match_tenant(key: str, api_keys: dict[str, str]) -> str | None:
    """The tenant for `key`, comparing against every configured key in constant time (no early exit
    on the first differing byte, so timing doesn't leak which prefix matched)."""
    found: str | None = None
    for known, tenant in api_keys.items():
        if secrets.compare_digest(key, known):
            found = tenant
    return found


def resolve_tenant(authorization: str | None, x_api_key: str | None, settings: Settings) -> str:
    """The tenant this request is scoped to. In dev mode (no keys) that's the configured tenant;
    otherwise it's the tenant the presented key maps to, and a bad or missing key is a 401."""
    if not settings.auth_enabled:
        return settings.tenant
    key = _present_key(authorization, x_api_key)
    if key is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "An API key is required (Authorization: Bearer <key>).",
                            headers=_UNAUTHORIZED)
    tenant = _match_tenant(key, settings.api_keys)
    if tenant is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key.", headers=_UNAUTHORIZED)
    return tenant


def current_tenant(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> str:
    """FastAPI dependency: the tenant for the request, read fresh from the environment each call."""
    return resolve_tenant(authorization, x_api_key, get_settings())
