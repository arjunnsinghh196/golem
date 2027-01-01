"""The workbench API: a thin FastAPI layer over the engine (Achievement 4, milestone 1).

It lists the practice claims, works a claim end to end into the worksheet the UI renders, drafts
the two letters, and records the adjuster's decision to the tamper-evident audit log. Every number
and clause comes from the engine; this layer only reshapes and routes.

    uvicorn golem.web.app:app --reload        # run from engine/

Documents still go to the model provider when facts are read live, so practice claims only until a
data agreement covers real files.
"""

from __future__ import annotations

import threading
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, Path as PathParam, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, field_validator

from golem import audit
from golem import deadlines as dl
from golem import usage
from golem.config import DEFAULT_UPLOADS_DIR, get_settings
from golem.currency import localize
from golem.errors import ConfigError, DataError, ExtractionError, GolemError
from golem.eval.baseline import GOLD_DECISIONS
from golem.ingest.documents import document_text
from golem.log import configure_logging, get_logger
from golem.payout import money
from golem.reason import coverage as cov
from golem.reason import eligibility as elig
from golem.store import Claim, Store, TenantStore
from golem.store.seed import seed_examples
from golem.web import cards, serialize
from golem.web.auth import current_tenant
from golem.workfile import coverage_letter, missing_documents_letter, work_claim

configure_logging()
log = get_logger(__name__)

ENGINE_ROOT = Path(__file__).resolve().parent.parent.parent
CLAIMS_DIR = (ENGINE_ROOT / "data" / "claims" / "examples").resolve()
INDIA_DIR = (ENGINE_ROOT / "data" / "claims" / "india").resolve()   # the Indian practice claims
PRACTICE_DIR = (ENGINE_ROOT / "data" / "claims" / "practice").resolve()   # 92 worked practice claims
GROUNDED_DIR = (ENGINE_ROOT / "data" / "claims" / "grounded").resolve()   # 44 real-storm/form claims
CASES_DIR = (ENGINE_ROOT / "data" / "cases" / "naturalization").resolve()   # N-400 eligibility cases
UPLOADS_DIR = DEFAULT_UPLOADS_DIR                            # gitignored: claim docs stay local
DEFAULT_WEB_DIST = ENGINE_ROOT / "web" / "dist"             # the frontend build, when present

MAX_FILES = 8
MAX_FILE_BYTES = 4 * 1024 * 1024        # a text PDF loss notice or estimate fits comfortably
MAX_TOTAL_BYTES = 16 * 1024 * 1024

PROVIDERS = {"anthropic", "groq"}       # the model providers a caller may name
MAX_ACTOR = 120                         # these go into the hash-chained audit trail; keep them sane
MAX_REASON = 2000

# A claim id is a short slug; cap it so a pathological path parameter can't reach the store or disk.
ClaimId = Annotated[str, PathParam(max_length=128)]


app = FastAPI(title="Golem workbench", version="0.1.0")

# The Vite dev server (localhost:5173) calls this API on localhost:8000.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

# Safety net: any deliberate engine error that an endpoint didn't map becomes a clean JSON error,
# never a 500 traceback. Config problems are the operator's (503), bad data the caller's (422),
# a failed model call a gateway error (502).
@app.exception_handler(GolemError)
async def _golem_error(request: Request, exc: GolemError) -> JSONResponse:
    status = 503 if isinstance(exc, ConfigError) else 422 if isinstance(exc, DataError) else 502
    log.warning("%s on %s: %s", type(exc).__name__, request.url.path, exc)
    return JSONResponse(status_code=status, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# The data store. The open database holds every tenant; a request is scoped to one by its API key
# (golem.web.auth). Each known tenant is seeded with the practice claims on first use.

_STORE: Store | None = None
_STORE_URL: str | None = None
# The ASGI server runs request handlers in worker threads, and the SPA fires several API calls at
# once on load. Opening + seeding the store is check-then-act (create the tenant if absent, import
# the claims), so two first-requests racing here would double-create a tenant (UNIQUE violation) and
# write concurrently (database is locked). This lock makes first-use init happen exactly once; every
# other caller waits and then gets the ready store. SQLite itself is SERIALIZED (threadsafety 3), so
# sharing the one connection across threads for ordinary reads/writes after that is safe.
_STORE_LOCK = threading.Lock()


def _known_tenants(s) -> list[str]:
    """Every tenant the API may serve: the dev tenant plus any an API key maps to."""
    return sorted({s.tenant, *s.api_keys.values()})


def _open_store() -> Store:
    """The open store, seeding each known tenant from the practice YAML on first use. Re-opens when
    GOLEM_DATABASE_URL changes, so tests can point it at a throwaway db. Thread-safe: init runs once."""
    global _STORE, _STORE_URL
    s = get_settings()
    if _STORE is not None and _STORE_URL == s.database_url:
        return _STORE
    with _STORE_LOCK:
        # Re-check inside the lock: another thread may have finished initializing while we waited.
        if _STORE is not None and _STORE_URL == s.database_url:
            return _STORE
        if _STORE is not None:
            _STORE.close()
        store = Store.open(s.database_url)
        for tenant_id in _known_tenants(s):
            # Examples and India carry document folders; practice and grounded keep their facts inline
            # (no documents seeded, so first-load stays quick). Every claim is tagged by collection.
            seed_examples(store, tenant_id=tenant_id, collection="examples")
            seed_examples(store, tenant_id=tenant_id, claims_dir=INDIA_DIR, collection="india")
            if s.seed_extra_claims:   # the 92 practice + 44 grounded claims (GOLEM_SEED_EXTRA_CLAIMS=0 to skip)
                seed_examples(store, tenant_id=tenant_id, claims_dir=PRACTICE_DIR,
                              with_documents=False, collection="practice")
                seed_examples(store, tenant_id=tenant_id, claims_dir=GROUNDED_DIR,
                              with_documents=False, collection="grounded")
        # Publish only once fully seeded, so no thread ever sees a half-seeded store.
        _STORE, _STORE_URL = store, s.database_url
        return _STORE


def tenant_store(tenant_id: str) -> TenantStore:
    """The store scoped to one tenant. The tenant has already been authenticated (auth.current_tenant)
    and seeded (_open_store), so this only narrows the handle."""
    return _open_store().tenant(tenant_id)


def reset_store() -> None:
    """Close and forget the cached store. Tests call this between cases."""
    global _STORE, _STORE_URL
    with _STORE_LOCK:
        if _STORE is not None:
            _STORE.close()
        _STORE, _STORE_URL = None, None


# ---------------------------------------------------------------------------
# Finding and working a claim


def _get_claim(tenant: str, claim_id: str) -> Claim:
    claim = tenant_store(tenant).get_claim(claim_id)
    if claim is None:
        raise HTTPException(status_code=404, detail=f"No claim with id {claim_id!r}.")
    return claim


def _work(tenant: str, claim_id: str, as_of: str | None, from_documents: bool, provider: str | None,
          documents: dict[str, str] | None = None):
    claim = _get_claim(tenant, claim_id)
    if provider is not None and provider.lower() not in PROVIDERS:
        raise HTTPException(status_code=422, detail="provider must be anthropic or groq.")
    try:
        when = date.fromisoformat(as_of) if as_of else date.today()
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Bad as_of date {as_of!r}; use YYYY-MM-DD.")
    try:
        return work_claim(claim.data, as_of=when, from_documents=from_documents,
                          documents=documents, provider=provider)
    except ConfigError as e:        # missing key / provider / SDK: an operator problem
        raise HTTPException(status_code=503, detail=str(e))
    except DataError as e:          # the claim is missing something it needs
        raise HTTPException(status_code=422, detail=str(e))
    except ExtractionError as e:    # the model call failed
        raise HTTPException(status_code=502, detail=f"Could not work the file: {e}")
    except Exception as e:          # anything unforeseen
        log.exception("working %s failed", claim_id)
        raise HTTPException(status_code=502, detail=f"Could not work the file: {e}")


# ---------------------------------------------------------------------------
# Read endpoints


@app.get("/api/health")
def health() -> dict:
    """Public: no API key needed. Reports whether auth is enabled, so a misconfigured (open)
    deployment is visible at a glance."""
    return {
        "ok": True,
        "auth": "enabled" if get_settings().auth_enabled else "disabled",
        "decisions": GOLD_DECISIONS,
    }


def _claims(tenant: str) -> list[dict]:
    """The claims this tenant can open, as summary rows."""
    out = []
    for c in tenant_store(tenant).list_claims():
        policy = c.data.get("policy") or {}
        out.append({
            "id": c.claim_id,
            "state": c.state.upper(),
            "summary": c.summary,
            "peril": c.peril,
            "form": policy.get("form"),
            "collection": c.data.get("collection"),
            "has_estimate": bool(c.data.get("estimate")),
            "has_documents": bool(c.documents_dir),
        })
    return out


@app.get("/api/claims")
def list_claims(tenant: str = Depends(current_tenant)) -> dict:
    """The claims this tenant can open."""
    return {"claims": _claims(tenant)}


def _deadline_counts(wf) -> dict:
    counts = {"overdue": 0, "missed": 0, "urgent": 0, "open": 0, "met": 0, "total": 0}
    for d in wf.deadlines:
        if d.status == "not_applicable":
            continue
        counts["total"] += 1
        if d.status in counts:
            counts[d.status] += 1
        if d.status == "open" and d.urgent:
            counts["urgent"] += 1
    return counts


@app.get("/api/queue")
def queue(as_of: str | None = None, ids: str | None = None, tenant: str = Depends(current_tenant)) -> dict:
    """One summary row per practice claim, worked with the engine: verdict, recommendation, the
    state of its deadlines and what's payable now. Drives the claims-queue dashboard. Real data
    only — the practice claims, no invented rows. `ids` (comma-separated) limits it to the claims
    the adjuster chose to work, and only those are worked."""
    chosen = {i.strip() for i in ids.split(",") if i.strip()} if ids else None
    rows = []
    agg = {"covered": 0, "partly_covered": 0, "not_covered": 0, "need_facts": 0, "no_walk": 0}
    attention = 0
    for summary in _claims(tenant):
        if chosen is not None and summary["id"] not in chosen:
            continue
        try:
            wf = _work(tenant, summary["id"], as_of, False, None)
        except HTTPException:
            continue
        counts = _deadline_counts(wf)
        verdict = wf.walk.verdict if wf.walk else ""
        agg[verdict if verdict in agg else "no_walk"] += 1
        escalate = wf.escalation.escalate if wf.escalation is not None else False
        if counts["overdue"] + counts["missed"] + counts["urgent"] or escalate:
            attention += 1
        stored = tenant_store(tenant).get_claim(summary["id"])
        rows.append({
            "id": wf.claim_id,
            "title": cards.title(stored.data) if stored else wf.claim_id,
            "kind": cards.kind(stored.data) if stored else wf.state,
            "state": wf.state,
            "state_name": dl.STATE_NAMES.get(wf.state, wf.state),
            "summary": wf.summary,
            "form": summary["form"],
            "verdict": verdict,
            "verdict_label": cov.VERDICTS.get(verdict, "") if verdict else "",
            "peril": wf.walk.peril if wf.walk else "",
            "decision": audit.recommendation(wf)["decision"],
            "net_now": serialize.to_display(
                {"net_now": str(wf.settlement.net_now)}, serialize.money_display(wf.currency))["net_now"]
            if wf.settlement is not None else None,
            "currency": serialize.money_display(wf.currency)["currency"],
            "deadlines": counts,
            "open_questions": len(wf.open_questions),
            "escalate": escalate,
            "has_documents": summary["has_documents"],
        })
    return {
        "rows": rows,
        "total": len(rows),
        "needs_attention": attention,
        "verdicts": agg,
        "as_of": as_of,
    }


@app.get("/api/claim/{claim_id}")
def get_claim(claim_id: ClaimId, as_of: str | None = None,
              from_documents: bool = False, provider: str | None = None,
              tenant: str = Depends(current_tenant)) -> dict:
    wf = _work(tenant, claim_id, as_of, from_documents, provider)
    out = serialize.workfile_to_dict(wf)
    stored = _get_claim(tenant, claim_id)
    out["card"] = cards.card(stored.data, tenant_store(tenant).get_documents(claim_id))
    return out


@app.get("/api/claim/{claim_id}/letters")
def get_letters(claim_id: ClaimId, as_of: str | None = None,
                from_documents: bool = False, provider: str | None = None,
                tenant: str = Depends(current_tenant)) -> dict:
    wf = _work(tenant, claim_id, as_of, from_documents, provider)
    letters = {"missing_documents": localize(missing_documents_letter(wf), wf.currency),
               "coverage": localize(coverage_letter(wf), wf.currency)}
    return serialize.to_display(letters, serialize.money_display(wf.currency))


# ---------------------------------------------------------------------------
# Decisions and the audit trail


class DecisionIn(BaseModel):
    # Reject unknown fields and trim whitespace, so the request contract is explicit.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: str
    actor: str = "unknown"
    amount: str | None = None
    reason: str = ""
    as_of: str | None = None
    from_documents: bool = False
    provider: str | None = None

    @field_validator("decision")
    @classmethod
    def _known_decision(cls, v: str) -> str:
        if v not in GOLD_DECISIONS:
            raise ValueError(f"decision must be one of {', '.join(GOLD_DECISIONS)}")
        return v

    @field_validator("actor")
    @classmethod
    def _bounded_actor(cls, v: str) -> str:
        v = v or "unknown"
        if len(v) > MAX_ACTOR:
            raise ValueError(f"actor is too long (max {MAX_ACTOR} characters)")
        return v

    @field_validator("reason")
    @classmethod
    def _bounded_reason(cls, v: str) -> str:
        if len(v) > MAX_REASON:
            raise ValueError(f"reason is too long (max {MAX_REASON} characters)")
        return v

    @field_validator("amount")
    @classmethod
    def _valid_amount(cls, v: str | None) -> str | None:
        if v in (None, ""):
            return None
        try:
            parsed = money(v)
        except (InvalidOperation, ValueError, ArithmeticError):
            raise ValueError("amount must be a number like 1234.56") from None
        if parsed < 0:
            raise ValueError("amount must not be negative")
        return str(parsed)

    @field_validator("provider")
    @classmethod
    def _known_provider(cls, v: str | None) -> str | None:
        if v is not None and v.lower() not in PROVIDERS:
            raise ValueError("provider must be anthropic or groq")
        return v


def _decision_dict(d) -> dict:
    return {
        "seq": d.seq, "at": d.at, "claim_id": d.claim_id, "actor": d.actor, "action": d.action,
        "is_correction": d.is_correction, "recommended": d.recommended, "final": d.final,
        "reason": d.reason,
    }


def _final_fields(decision: str, amount: str | None, recommendation: dict) -> tuple[str, bool, dict]:
    """Classify the adjuster's call against Golem's: an 'edit' (a correction) when the decision or
    the amount differs, otherwise an 'approve'. Mirrors the old JSONL audit logic."""
    final_amount = None if amount in (None, "") else str(money(amount))
    changed = (decision != recommendation.get("decision")) or \
              (final_amount is not None and final_amount != recommendation.get("amount"))
    return ("edit" if changed else "approve"), changed, {"decision": decision, "amount": final_amount}


def _to_policy_currency(amount: str | None, wf, rec: dict) -> str | None:
    """An amount the adjuster typed in the display currency, back in the policy's currency, so the
    audit trail records what the policy pays. Typing the shown recommendation keeps it exact."""
    shown = serialize.money_display(wf.currency)
    if amount in (None, "") or not shown["rate"]:
        return amount
    if rec.get("amount") is not None and serialize.to_display({"amount": rec["amount"]}, shown)["amount"] == str(money(amount)):
        return rec["amount"]
    return str(money(money(amount) * Decimal(str(shown["rate"]))))


@app.post("/api/claim/{claim_id}/decision")
def record_decision(claim_id: ClaimId, body: DecisionIn,
                    tenant: str = Depends(current_tenant)) -> dict:
    wf = _work(tenant, claim_id, body.as_of, body.from_documents, body.provider)
    rec = audit.recommendation(wf)
    action, is_correction, final = _final_fields(body.decision, _to_policy_currency(body.amount, wf, rec), rec)
    d = tenant_store(tenant).record_decision(
        wf.claim_id, actor=body.actor or "unknown", action=action, recommended=rec,
        final=final, is_correction=is_correction, reason=body.reason,
    )
    return _decision_dict(d)


@app.get("/api/claim/{claim_id}/audit")
def get_claim_audit(claim_id: ClaimId, tenant: str = Depends(current_tenant)) -> dict:
    t = tenant_store(tenant)
    entries = t.decisions(claim_id)
    problems = t.verify()   # the chain is tenant-wide; verify the whole trail
    return {
        "claim_id": claim_id,
        "entries": [_decision_dict(d) for d in entries],
        "corrections": sum(1 for d in entries if d.is_correction),
        "chain_intact": not problems,
        "problems": problems,
    }


@app.get("/api/audit/export")
def export_audit(tenant: str = Depends(current_tenant)) -> dict:
    """The tenant's whole audit trail as a portable, self-verifying document: the entries plus the
    genesis and chain state. Keep a copy off-system; re-check it any time with
    `golem.auditlog.verify_entries` (or `golem-audit-verify --file`), no store access needed."""
    return tenant_store(tenant).export_audit()


@app.delete("/api/claim/{claim_id}/documents")
def erase_documents(claim_id: ClaimId, actor: str = "unknown", reason: str = "",
                    tenant: str = Depends(current_tenant)) -> dict:
    """Erase a claim's stored document text (store rows + the local provenance copies). The claim and
    its decision history stay; the deletion is recorded as an `erase_documents` event in the
    tamper-evident audit trail, so the chain shows what became of the data. Data-minimization and
    right-to-erasure; retention-window purges run through `golem-retention`."""
    _get_claim(tenant, claim_id)   # 404 if the claim isn't this tenant's
    actor = (actor or "unknown").strip()[:MAX_ACTOR]
    reason = (reason or "on request").strip()[:MAX_REASON]
    t = tenant_store(tenant)
    removed = t.delete_documents(claim_id)
    _remove_upload_copies(tenant, claim_id)
    if removed:
        t.record_event(claim_id, actor=actor, action="erase_documents",
                       detail={"documents": removed, "reason": reason}, reason=reason)
    return {"claim_id": claim_id, "removed": removed, "count": len(removed)}


def _read_uploads(files: list[UploadFile]) -> dict[str, str]:
    """Read uploaded documents to {filename: text}. A PDF's text is extracted; a .txt is decoded.
    Anything else (an image, a scanned PDF with no text layer) is refused with a clear message, not
    silently dropped — the model must never "read" facts out of an empty document."""
    if not files:
        raise HTTPException(status_code=422, detail="No documents were uploaded.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=422, detail=f"Too many files (max {MAX_FILES}).")
    docs: dict[str, str] = {}
    total = 0
    for f in files:
        raw = f.file.read()
        total += len(raw)
        name = Path(f.filename or "document").name
        if len(raw) > MAX_FILE_BYTES:
            raise HTTPException(status_code=422, detail=f"{name} is too large (max 4 MB).")
        if total > MAX_TOTAL_BYTES:
            raise HTTPException(status_code=422, detail="The documents are too large in total (max 16 MB).")
        try:
            docs[name] = document_text(name, raw)
        except DataError as e:
            raise HTTPException(status_code=422, detail=f"{name}: {e}")
    return docs


def _save_uploads(tenant: str, claim_id: str, docs: dict[str, str]) -> None:
    """Keep a local copy of what was read, for provenance, under the tenant's own folder.
    Gitignored, never committed."""
    folder = UPLOADS_DIR / tenant / claim_id
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in docs.items():
        (folder / name).write_text(text, encoding="utf-8")


def _remove_upload_copies(tenant: str, claim_id: str) -> None:
    """Delete the local provenance copies of a claim's uploads (the store is authoritative)."""
    folder = UPLOADS_DIR / tenant / claim_id
    if not folder.is_dir():
        return
    for child in folder.iterdir():
        try:
            if child.is_file():
                child.unlink()
        except OSError as e:
            log.warning("could not remove upload copy %s: %s", child, e)
    try:
        folder.rmdir()
    except OSError:
        pass


@app.post("/api/claim/{claim_id}/read-documents")
async def read_documents(claim_id: ClaimId, files: list[UploadFile] = File(...),
                         as_of: str | None = None, provider: str | None = None,
                         tenant: str = Depends(current_tenant)) -> dict:
    """Read uploaded documents for a claim: pull out the facts (each quote checked against the
    document), then re-work the claim with those facts. Facts typed into the claim still override
    what's read, so an adjuster's correction wins. Calls the model provider."""
    claim = _get_claim(tenant, claim_id)
    if not (claim.data.get("policy") or {}).get("form"):
        raise HTTPException(status_code=422, detail="This claim has no policy form, so there's no coverage walk to run.")

    docs = _read_uploads(files)
    t = tenant_store(tenant)
    t.put_documents(claim_id, docs)          # keep the uploads in the store
    _save_uploads(tenant, claim_id, docs)    # and a local copy for provenance

    with usage.collect() as records:         # capture any model calls the walk makes
        wf = _work(tenant, claim_id, as_of, True, provider, documents=docs)
    for r in records:
        t.record_usage(provider=r.provider, model=r.model, operation=r.operation,
                       prompt_tokens=r.prompt_tokens, completion_tokens=r.completion_tokens,
                       total_tokens=r.total_tokens, cost_usd=r.cost_usd, priced=r.priced,
                       claim_id=claim_id, at=r.at)

    out = serialize.workfile_to_dict(wf)
    out["usage"] = {
        "calls": len(records),
        "total_tokens": sum(r.total_tokens for r in records),
        "estimated_cost_usd": str(sum((r.cost_usd for r in records), Decimal(0))),
    }
    return out


@app.get("/api/audit")
def get_audit(tenant: str = Depends(current_tenant)) -> dict:
    """The whole decision trail for this tenant, with the chain-verify result."""
    t = tenant_store(tenant)
    entries = t.decisions()
    problems = t.verify()
    return {
        "entries": [_decision_dict(d) for d in entries],
        "corrections": sum(1 for d in entries if d.is_correction),
        "chain_intact": not problems,
        "problems": problems,
    }


def _usage_dict(u) -> dict:
    return {
        "seq": u.seq, "at": u.at, "claim_id": u.claim_id, "provider": u.provider, "model": u.model,
        "operation": u.operation, "prompt_tokens": u.prompt_tokens,
        "completion_tokens": u.completion_tokens, "total_tokens": u.total_tokens,
        "estimated_cost_usd": str(u.cost_usd), "priced": u.priced,
    }


@app.get("/api/usage")
def get_usage(claim_id: str | None = None, tenant: str = Depends(current_tenant)) -> dict:
    """This tenant's model-call usage: per-call rows and the running totals. Cost is estimated from
    the configured per-model price (golem/usage.py); token counts are exact."""
    t = tenant_store(tenant)
    return {"summary": t.usage_summary(), "entries": [_usage_dict(u) for u in t.usage(claim_id)]}


# ---------------------------------------------------------------------------
# Immigration Desk — N-400 naturalization eligibility. The cases are source-grounded YAML (no tenant
# data), read from disk and walked by golem.reason.eligibility; the rulebook quotes attach when the
# sources are fetched locally, and cites show alone otherwise. Same shape as the claims queue.

def _case_path(case_id: str) -> Path:
    """The case YAML for an id, guarded against a path that escapes the cases folder."""
    p = (CASES_DIR / f"{case_id}.yaml").resolve()
    if p.parent != CASES_DIR or not p.is_file():
        raise HTTPException(status_code=404, detail=f"no naturalization case {case_id!r}")
    return p


@app.get("/api/cases")
def list_cases(tenant: str = Depends(current_tenant)) -> dict:
    """The N-400 eligibility queue: one row per practice case, with its verdict."""
    rows = []
    for path in sorted(CASES_DIR.glob("*.yaml")):
        e = elig.assess_file(path)
        rows.append(serialize.case_row(e, path.stem))
    return {"cases": rows}


@app.get("/api/case/{case_id}")
def get_case(case_id: ClaimId, tenant: str = Depends(current_tenant)) -> dict:
    """One case walked end to end: the verdict, each statutory gate with its cite (and quote when the
    rulebook is fetched), the physical-presence day count, questions, escalation and the disclaimer."""
    e = elig.assess_file(_case_path(case_id))
    return serialize.eligibility_to_dict(e)


# ---------------------------------------------------------------------------
# Serving the built frontend. In a deploy this one process serves both /api and the app, so the SPA
# talks to its own origin (no CORS, no separate static host). Enabled only when a build is present
# (GOLEM_WEB_DIST, or engine/web/dist); in dev the Vite server serves the UI and this stays dormant.


def _web_dist() -> Path | None:
    cfg = get_settings()
    base = Path(cfg.web_dist) if cfg.web_dist else DEFAULT_WEB_DIST
    return base if (base / "index.html").is_file() else None


@app.get("/{full_path:path}", include_in_schema=False)
def spa(full_path: str) -> FileResponse:
    """Serve the built SPA: a real asset by its path, otherwise the app's index.html (the client
    renders from there). Declared last, so every /api route is matched first."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found.")
    dist = _web_dist()
    if dist is None:
        raise HTTPException(status_code=404, detail=(
            "No built frontend to serve. Run `npm run build` in engine/web, or set GOLEM_WEB_DIST."))
    root = dist.resolve()
    if full_path:
        asset = (dist / full_path).resolve()
        # Serve it only if it's a real file inside the build (never escape the folder).
        if asset.is_file() and (asset == root or root in asset.parents):
            return FileResponse(asset)
    return FileResponse(root / "index.html")
