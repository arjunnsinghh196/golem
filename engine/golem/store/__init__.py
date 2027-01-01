"""The engine's data store: claims, documents and the decision trail, in a real database.

SQLite today, Postgres-ready by design. Everything goes through this package — no module builds
SQL of its own — and every row belongs to a tenant (an adjusting firm or TPA). You never query the
store directly for one tenant's data; you take a `TenantStore` bound to that tenant, and it scopes
every statement, so one firm can't read or write another's claims.

    store = Store.open()          # GOLEM_DATABASE_URL, default a sqlite file under data/
    store.create_tenant("acme", "Acme Adjusting")
    t = store.tenant("acme")
    t.put_claim("TX-ROOF-001", state="TX", line="homeowners", peril="wind",
                summary="...", documents_dir="tx-roof", data={...})
    t.record_decision("TX-ROOF-001", actor="maya", action="approve",
                      recommended={...}, final={...}, is_correction=False, reason="")
    t.verify()                    # [] when the decision chain is intact

Porting to Postgres touches only this file: swap `connect()` to open a psycopg connection, change
the `?` placeholders to `%s`, store the JSON columns as `jsonb`, and use `ON CONFLICT` upserts
(SQLite already understands that syntax). The models, the tenant scoping and every caller stay put.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from golem import auditlog, crypto
from golem.auditlog import GENESIS
from golem.config import get_settings
from golem.errors import StoreError
from golem.log import get_logger
from golem.store.models import Claim, Decision, Document, Tenant, Usage

__all__ = ["Store", "TenantStore", "Tenant", "Claim", "Document", "Decision", "Usage", "connect"]

log = get_logger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS tenants (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claims (
    tenant_id     TEXT NOT NULL REFERENCES tenants(id),
    claim_id      TEXT NOT NULL,
    state         TEXT NOT NULL DEFAULT '',
    line          TEXT NOT NULL DEFAULT '',
    peril         TEXT NOT NULL DEFAULT '',
    summary       TEXT NOT NULL DEFAULT '',
    documents_dir TEXT,
    data          TEXT NOT NULL DEFAULT '{}',   -- JSON: the full claim (jsonb in Postgres)
    created_at    TEXT NOT NULL,
    PRIMARY KEY (tenant_id, claim_id)
);
CREATE TABLE IF NOT EXISTS documents (
    tenant_id  TEXT NOT NULL REFERENCES tenants(id),
    claim_id   TEXT NOT NULL,
    name       TEXT NOT NULL,
    content    TEXT NOT NULL,
    byte_size  INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (tenant_id, claim_id, name)
);
CREATE TABLE IF NOT EXISTS decisions (
    tenant_id     TEXT NOT NULL REFERENCES tenants(id),
    seq           INTEGER NOT NULL,
    claim_id      TEXT NOT NULL,
    actor         TEXT NOT NULL,
    action        TEXT NOT NULL,
    recommended   TEXT NOT NULL DEFAULT '{}',   -- JSON
    final         TEXT NOT NULL DEFAULT '{}',   -- JSON
    is_correction INTEGER NOT NULL,
    reason        TEXT NOT NULL DEFAULT '',
    at            TEXT NOT NULL,
    prev_hash     TEXT NOT NULL,
    entry_hash    TEXT NOT NULL,
    PRIMARY KEY (tenant_id, seq)
);
CREATE TABLE IF NOT EXISTS usage (
    tenant_id         TEXT NOT NULL REFERENCES tenants(id),
    seq               INTEGER NOT NULL,
    claim_id          TEXT,
    provider          TEXT NOT NULL,
    model             TEXT NOT NULL,
    operation         TEXT NOT NULL,
    prompt_tokens     INTEGER NOT NULL,
    completion_tokens INTEGER NOT NULL,
    total_tokens      INTEGER NOT NULL,
    cost_usd          TEXT NOT NULL,         -- estimated; Decimal stored as a string
    priced            INTEGER NOT NULL,
    at                TEXT NOT NULL,
    PRIMARY KEY (tenant_id, seq)
);
CREATE INDEX IF NOT EXISTS idx_documents_claim ON documents(tenant_id, claim_id);
CREATE INDEX IF NOT EXISTS idx_decisions_claim ON decisions(tenant_id, claim_id);
CREATE INDEX IF NOT EXISTS idx_usage_claim ON usage(tenant_id, claim_id);
"""


def _target(url: str | None = None) -> str:
    """Resolve a database URL to a sqlite target: a file path, or ':memory:'."""
    url = url or get_settings().database_url
    if url.startswith("sqlite:///"):
        target = url[len("sqlite:///"):]
    elif url.startswith("sqlite://"):            # sqlite://:memory: and friends
        target = url[len("sqlite://"):]
    elif "://" in url:
        scheme = url.split("://", 1)[0]
        raise StoreError(f"Unsupported database URL scheme {scheme!r}: only sqlite is supported")
    else:
        target = url
    return target


def connect(url: str | None = None) -> sqlite3.Connection:
    """Open a connection from a database URL. Only sqlite is supported today:
    `sqlite:///path/to.db`, `sqlite:///:memory:`, or a bare path."""
    target = _target(url)
    if target != ":memory:":
        Path(target).expanduser().parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: callers may use this connection from more than one thread (the Store
    # opens one per thread for file DBs; see Store). busy_timeout makes a thread wait for a transient
    # write lock instead of raising "database is locked".
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    """The data store. Create tenants here, then work within one via `tenant()`.

    Concurrency: the ASGI server runs request handlers in worker threads. A single sqlite connection
    shared across them caused "database is locked" and API-misuse errors under load, so each thread
    gets its own connection to a file database (opened on first use, via the `conn` property). An
    in-memory database is inherently single-connection — every new connection is a separate empty DB
    — so for `:memory:` one connection is shared (its use is single-threaded anyway, e.g. in tests).
    """

    def __init__(self, url: str | None = None):
        self._url = url
        self._memory = _target(url) == ":memory:"
        self._local = threading.local()
        self._all: list[sqlite3.Connection] = []          # every opened connection, for close()
        self._all_lock = threading.Lock()
        self._shared: sqlite3.Connection | None = connect(url) if self._memory else None

    @property
    def conn(self) -> sqlite3.Connection:
        """This thread's connection (or the shared one for an in-memory DB)."""
        if self._shared is not None:
            return self._shared
        c: sqlite3.Connection | None = getattr(self._local, "conn", None)
        if c is None:
            c = connect(self._url)
            self._local.conn = c
            with self._all_lock:
                self._all.append(c)
        return c

    @classmethod
    def open(cls, url: str | None = None) -> Store:
        store = cls(url)
        store.init_schema()
        return store

    def init_schema(self) -> None:
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        if self._shared is not None:
            self._shared.close()
            self._shared = None
            return
        with self._all_lock:
            conns, self._all = self._all, []
        for c in conns:
            try:
                c.close()
            except sqlite3.Error:
                pass
        self._local = threading.local()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- tenants --------------------------------------------------------------

    def create_tenant(self, tenant_id: str, name: str) -> Tenant:
        if self.get_tenant(tenant_id) is not None:
            raise StoreError(f"Tenant {tenant_id!r} already exists")
        at = _now()
        self.conn.execute("INSERT INTO tenants (id, name, created_at) VALUES (?, ?, ?)",
                          (tenant_id, name, at))
        self.conn.commit()
        log.info("created tenant %s", tenant_id)
        return Tenant(id=tenant_id, name=name, created_at=at)

    def get_tenant(self, tenant_id: str) -> Tenant | None:
        row = self.conn.execute(
            "SELECT id, name, created_at FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
        return Tenant(**row) if row else None

    def tenants(self) -> list[Tenant]:
        rows = self.conn.execute("SELECT id, name, created_at FROM tenants ORDER BY id").fetchall()
        return [Tenant(**r) for r in rows]

    def tenant(self, tenant_id: str) -> TenantStore:
        """A view of the store scoped to one tenant. Raises if the tenant doesn't exist."""
        if self.get_tenant(tenant_id) is None:
            raise StoreError(f"No tenant {tenant_id!r}")
        return TenantStore(self, tenant_id)

    def verify_all(self) -> dict[str, list[str]]:
        """Verify every tenant's audit chain. Returns {tenant_id: problems}, only tenants with a
        broken chain; empty means every trail is intact."""
        broken: dict[str, list[str]] = {}
        for tenant in self.tenants():
            problems = self.tenant(tenant.id).verify()
            if problems:
                broken[tenant.id] = problems
        return broken

    def reencrypt_documents(self) -> int:
        """Re-write every document's content through the current encryption setting, across all
        tenants. Returns how many rows changed. With a key set, encrypts any plaintext row at rest;
        a no-op when encryption is off or everything is already encrypted. Used by `golem-encrypt`."""
        rows = self.conn.execute(
            "SELECT tenant_id, claim_id, name, content FROM documents").fetchall()
        changed = 0
        for r in rows:
            if crypto.is_encrypted(r["content"]):
                continue                           # already at rest: leave it (keeps this idempotent)
            new = crypto.encrypt_text(r["content"])
            if new != r["content"]:                # only differs when a key is set
                self.conn.execute(
                    "UPDATE documents SET content = ? WHERE tenant_id = ? AND claim_id = ? AND name = ?",
                    (new, r["tenant_id"], r["claim_id"], r["name"]))
                changed += 1
        self.conn.commit()
        return changed


class TenantStore:
    """Everything one tenant can touch. Every statement is scoped to this tenant's id."""

    def __init__(self, store: Store, tenant_id: str):
        self._store = store
        self.tenant_id = tenant_id

    @property
    def conn(self) -> sqlite3.Connection:
        return self._store.conn

    # -- claims ---------------------------------------------------------------

    def put_claim(self, claim_id: str, *, state: str = "", line: str = "", peril: str = "",
                  summary: str = "", documents_dir: str | None = None,
                  data: dict | None = None) -> Claim:
        """Insert or replace a claim for this tenant."""
        existing = self.get_claim(claim_id)
        at = existing.created_at if existing else _now()
        # default=str turns YAML dates (date_of_loss, event dates) into ISO strings.
        payload = json.dumps(data or {}, ensure_ascii=False, default=str)
        self.conn.execute(
            """INSERT INTO claims
                   (tenant_id, claim_id, state, line, peril, summary, documents_dir, data, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (tenant_id, claim_id) DO UPDATE SET
                   state=excluded.state, line=excluded.line, peril=excluded.peril,
                   summary=excluded.summary, documents_dir=excluded.documents_dir, data=excluded.data""",
            (self.tenant_id, claim_id, state, line, peril, summary, documents_dir, payload, at))
        self.conn.commit()
        return Claim(self.tenant_id, claim_id, state, line, peril, summary,
                     documents_dir, data or {}, at)

    def get_claim(self, claim_id: str) -> Claim | None:
        row = self.conn.execute(
            "SELECT * FROM claims WHERE tenant_id = ? AND claim_id = ?",
            (self.tenant_id, claim_id)).fetchone()
        return self._claim(row) if row else None

    def list_claims(self) -> list[Claim]:
        rows = self.conn.execute(
            "SELECT * FROM claims WHERE tenant_id = ? ORDER BY claim_id", (self.tenant_id,)).fetchall()
        return [self._claim(r) for r in rows]

    @staticmethod
    def _claim(row: sqlite3.Row) -> Claim:
        return Claim(row["tenant_id"], row["claim_id"], row["state"], row["line"], row["peril"],
                     row["summary"], row["documents_dir"], json.loads(row["data"]), row["created_at"])

    # -- documents ------------------------------------------------------------

    def put_document(self, claim_id: str, name: str, content: str) -> Document:
        at = _now()
        size = len(content.encode("utf-8"))        # the plaintext size, before any encryption
        stored = crypto.encrypt_text(content)      # encrypted at rest when GOLEM_ENCRYPTION_KEY is set
        self.conn.execute(
            """INSERT INTO documents (tenant_id, claim_id, name, content, byte_size, created_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT (tenant_id, claim_id, name) DO UPDATE SET
                   content=excluded.content, byte_size=excluded.byte_size""",
            (self.tenant_id, claim_id, name, stored, size, at))
        self.conn.commit()
        return Document(self.tenant_id, claim_id, name, content, size, at)

    def put_documents(self, claim_id: str, documents: dict[str, str]) -> list[Document]:
        return [self.put_document(claim_id, name, content) for name, content in documents.items()]

    def get_documents(self, claim_id: str) -> dict[str, str]:
        """The claim's documents as {name: content}, the shape the fact reader wants. Decrypts any
        content stored at rest (plaintext rows pass straight through)."""
        rows = self.conn.execute(
            "SELECT name, content FROM documents WHERE tenant_id = ? AND claim_id = ? ORDER BY name",
            (self.tenant_id, claim_id)).fetchall()
        return {r["name"]: crypto.decrypt_text(r["content"]) for r in rows}

    def delete_documents(self, claim_id: str) -> list[str]:
        """Delete all stored document content for a claim. Returns the names removed. Leaves the
        claim and the audit trail intact — the caller records the deletion as an audit event."""
        rows = self.conn.execute(
            "SELECT name FROM documents WHERE tenant_id = ? AND claim_id = ? ORDER BY name",
            (self.tenant_id, claim_id)).fetchall()
        names = [r["name"] for r in rows]
        if names:
            self.conn.execute("DELETE FROM documents WHERE tenant_id = ? AND claim_id = ?",
                              (self.tenant_id, claim_id))
            self.conn.commit()
        return names

    def documents_before(self, cutoff: str) -> dict[str, list[str]]:
        """Stored documents created before `cutoff` (ISO string), as {claim_id: [names]}."""
        rows = self.conn.execute(
            "SELECT claim_id, name FROM documents WHERE tenant_id = ? AND created_at < ? "
            "ORDER BY claim_id, name", (self.tenant_id, cutoff)).fetchall()
        out: dict[str, list[str]] = {}
        for r in rows:
            out.setdefault(r["claim_id"], []).append(r["name"])
        return out

    def purge_documents_before(self, cutoff: str) -> dict[str, list[str]]:
        """Delete stored documents created before `cutoff`. Returns what was removed, per claim, so
        the caller can record each deletion in the audit trail. The audit trail is untouched."""
        purged = self.documents_before(cutoff)
        if purged:
            self.conn.execute("DELETE FROM documents WHERE tenant_id = ? AND created_at < ?",
                              (self.tenant_id, cutoff))
            self.conn.commit()
        return purged

    # -- the hash-chained audit trail -----------------------------------------

    def _append(self, claim_id: str, *, actor: str, action: str, recommended: dict, final: dict,
                is_correction: bool, reason: str, at: str | None) -> Decision:
        """Append one entry to this tenant's tamper-evident chain and return it."""
        at = at or _now()
        row = self.conn.execute(
            "SELECT seq, entry_hash FROM decisions WHERE tenant_id = ? ORDER BY seq DESC LIMIT 1",
            (self.tenant_id,)).fetchone()
        seq = (row["seq"] + 1) if row else 1
        prev_hash = row["entry_hash"] if row else GENESIS
        entry_hash = auditlog.entry_hash({
            "seq": seq, "at": at, "claim_id": claim_id, "actor": actor, "action": action,
            "recommended": recommended, "final": final, "is_correction": is_correction,
            "reason": reason, "prev_hash": prev_hash,
        })
        self.conn.execute(
            """INSERT INTO decisions (tenant_id, seq, claim_id, actor, action, recommended, final,
                                      is_correction, reason, at, prev_hash, entry_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (self.tenant_id, seq, claim_id, actor, action, json.dumps(recommended, ensure_ascii=False),
             json.dumps(final, ensure_ascii=False), int(is_correction), reason, at, prev_hash, entry_hash))
        self.conn.commit()
        return Decision(self.tenant_id, seq, claim_id, actor, action, recommended, final,
                        is_correction, reason, at, prev_hash, entry_hash)

    def record_decision(self, claim_id: str, *, actor: str, action: str, recommended: dict,
                         final: dict, is_correction: bool, reason: str = "",
                         at: str | None = None) -> Decision:
        return self._append(claim_id, actor=actor, action=action, recommended=recommended,
                            final=final, is_correction=is_correction, reason=reason, at=at)

    def record_event(self, claim_id: str, *, actor: str, action: str, detail: dict | None = None,
                     reason: str = "", at: str | None = None) -> Decision:
        """Record a non-decision event (e.g. a document deletion) in the same tamper-evident chain,
        so the trail shows not just who decided what but what became of the data. `detail` is kept
        in the entry's `final` field; it is never a correction."""
        return self._append(claim_id, actor=actor, action=action, recommended={},
                            final=detail or {}, is_correction=False, reason=reason, at=at)

    def decisions(self, claim_id: str | None = None) -> list[Decision]:
        if claim_id is None:
            rows: Iterable[sqlite3.Row] = self.conn.execute(
                "SELECT * FROM decisions WHERE tenant_id = ? ORDER BY seq", (self.tenant_id,)).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM decisions WHERE tenant_id = ? AND claim_id = ? ORDER BY seq",
                (self.tenant_id, claim_id)).fetchall()
        return [self._decision(r) for r in rows]

    def corrections(self, claim_id: str | None = None) -> list[Decision]:
        return [d for d in self.decisions(claim_id) if d.is_correction]

    @staticmethod
    def _entry(d: Decision) -> dict:
        """One audit entry as a plain dict, carrying everything needed to re-verify it."""
        return {
            "seq": d.seq, "at": d.at, "claim_id": d.claim_id, "actor": d.actor, "action": d.action,
            "recommended": d.recommended, "final": d.final, "is_correction": d.is_correction,
            "reason": d.reason, "prev_hash": d.prev_hash, "entry_hash": d.entry_hash,
        }

    def verify(self) -> list[str]:
        """Check this tenant's audit chain. Empty means intact; otherwise one problem per break."""
        return auditlog.verify_entries([self._entry(d) for d in self.decisions()])

    def export_audit(self) -> dict:
        """The whole audit trail as a portable, self-verifying document: the entries plus the genesis
        and the chain state. Anyone can re-check it with `golem.auditlog.verify_entries` and this
        file alone — no access to the store needed."""
        entries = [self._entry(d) for d in self.decisions()]
        problems = auditlog.verify_entries(entries)
        return {
            "tenant": self.tenant_id,
            "exported_at": _now(),
            "algorithm": "sha256 over canonical JSON (sorted keys), prev_hash-chained",
            "genesis": GENESIS,
            "count": len(entries),
            "chain_intact": not problems,
            "problems": problems,
            "entries": entries,
        }

    @staticmethod
    def _decision(row: sqlite3.Row) -> Decision:
        return Decision(row["tenant_id"], row["seq"], row["claim_id"], row["actor"], row["action"],
                        json.loads(row["recommended"]), json.loads(row["final"]),
                        bool(row["is_correction"]), row["reason"], row["at"],
                        row["prev_hash"], row["entry_hash"])

    # -- model-call usage ledger ----------------------------------------------

    def record_usage(self, *, provider: str, model: str, operation: str, prompt_tokens: int,
                     completion_tokens: int, total_tokens: int, cost_usd: Decimal, priced: bool,
                     claim_id: str | None = None, at: str | None = None) -> Usage:
        at = at or _now()
        row = self.conn.execute(
            "SELECT seq FROM usage WHERE tenant_id = ? ORDER BY seq DESC LIMIT 1",
            (self.tenant_id,)).fetchone()
        seq = (row["seq"] + 1) if row else 1
        self.conn.execute(
            """INSERT INTO usage (tenant_id, seq, claim_id, provider, model, operation,
                                  prompt_tokens, completion_tokens, total_tokens, cost_usd, priced, at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (self.tenant_id, seq, claim_id, provider, model, operation, prompt_tokens,
             completion_tokens, total_tokens, str(cost_usd), int(priced), at))
        self.conn.commit()
        return Usage(self.tenant_id, seq, claim_id, provider, model, operation, prompt_tokens,
                     completion_tokens, total_tokens, cost_usd, priced, at)

    def usage(self, claim_id: str | None = None) -> list[Usage]:
        if claim_id is None:
            rows: Iterable[sqlite3.Row] = self.conn.execute(
                "SELECT * FROM usage WHERE tenant_id = ? ORDER BY seq", (self.tenant_id,)).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM usage WHERE tenant_id = ? AND claim_id = ? ORDER BY seq",
                (self.tenant_id, claim_id)).fetchall()
        return [self._usage(r) for r in rows]

    def usage_summary(self) -> dict:
        """This tenant's totals: calls, tokens, and estimated cost. `priced` is False if any call
        used a model with no price set (so the cost is a floor, not the whole bill)."""
        rows = self.usage()
        cost = sum((u.cost_usd for u in rows), Decimal(0))
        return {
            "calls": len(rows),
            "prompt_tokens": sum(u.prompt_tokens for u in rows),
            "completion_tokens": sum(u.completion_tokens for u in rows),
            "total_tokens": sum(u.total_tokens for u in rows),
            "estimated_cost_usd": str(cost),
            "priced": all(u.priced for u in rows),
        }

    @staticmethod
    def _usage(row: sqlite3.Row) -> Usage:
        return Usage(row["tenant_id"], row["seq"], row["claim_id"], row["provider"], row["model"],
                     row["operation"], row["prompt_tokens"], row["completion_tokens"],
                     row["total_tokens"], Decimal(row["cost_usd"]), bool(row["priced"]), row["at"])
