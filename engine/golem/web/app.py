"""The workbench API: a thin FastAPI layer over the engine (Achievement 4, milestone 1).

It lists the practice claims, works a claim end to end into the worksheet the UI renders, drafts
the two letters, and records the adjuster's decision to the tamper-evident audit log. Every number
and clause comes from the engine; this layer only reshapes and routes.

    uvicorn golem.web.app:app --reload        # run from engine/

Documents still go to the model provider when facts are read live, so practice claims only until a
data agreement covers real files.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from golem import audit
from golem import deadlines as dl
from golem.config import get_settings
from golem.errors import ConfigError, DataError, ExtractionError, GolemError
from golem.eval.baseline import GOLD_DECISIONS
from golem.log import configure_logging, get_logger
from golem.reason import coverage as cov
from golem.reason import facts as factreader
from golem.web import serialize
from golem.workfile import coverage_letter, missing_documents_letter, work_file

configure_logging()
log = get_logger(__name__)

ENGINE_ROOT = Path(__file__).resolve().parent.parent.parent
CLAIMS_DIR = (ENGINE_ROOT / "data" / "claims" / "examples").resolve()
UPLOADS_DIR = ENGINE_ROOT / "data" / "claims" / "uploads"   # gitignored: claim docs stay local

MAX_FILES = 8
MAX_FILE_BYTES = 512 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024


def audit_log_path() -> Path:
    """Where decisions are recorded. Overridable with GOLEM_AUDIT_LOG (tests point it elsewhere)."""
    return get_settings().audit_log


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
# Finding a claim


def _claim_index() -> dict[str, Path]:
    """Map a claim id (its `id` field, and its filename stem as a fallback) to its YAML path."""
    index: dict[str, Path] = {}
    for path in sorted(CLAIMS_DIR.glob("*.yaml")):
        index.setdefault(path.stem, path)
        try:
            claim = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        cid = claim.get("id")
        if cid:
            index[str(cid)] = path
    return index


def _resolve(claim_id: str) -> Path:
    path = _claim_index().get(claim_id)
    if path is None:
        raise HTTPException(status_code=404, detail=f"No practice claim with id {claim_id!r}.")
    # Defence in depth: never serve a file outside the examples folder.
    resolved = path.resolve()
    if CLAIMS_DIR not in resolved.parents:
        raise HTTPException(status_code=404, detail="Claim is outside the examples folder.")
    return resolved


def _work(claim_id: str, as_of: str | None, from_documents: bool, provider: str | None):
    path = _resolve(claim_id)
    try:
        when = date.fromisoformat(as_of) if as_of else date.today()
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Bad as_of date {as_of!r}; use YYYY-MM-DD.")
    try:
        return work_file(path, as_of=when, from_documents=from_documents, provider=provider)
    except ConfigError as e:        # missing key / provider / SDK: an operator problem
        raise HTTPException(status_code=503, detail=str(e))
    except DataError as e:          # the claim file is missing something it needs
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
    return {"ok": True, "claims_dir": str(CLAIMS_DIR), "decisions": GOLD_DECISIONS}


@app.get("/api/claims")
def list_claims() -> dict:
    """The practice claims a junior can open, newest naming first."""
    out = []
    seen: set[Path] = set()
    for path in sorted(CLAIMS_DIR.glob("*.yaml")):
        if path in seen:
            continue
        seen.add(path)
        try:
            claim = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        policy = claim.get("policy") or {}
        out.append({
            "id": str(claim.get("id", path.stem)),
            "state": str(claim.get("state", "")).upper(),
            "summary": str(claim.get("summary", "")).strip(),
            "form": policy.get("form"),
            "has_estimate": bool(claim.get("estimate")),
            "has_documents": bool(claim.get("documents_dir")),
        })
    return {"claims": out}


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
def queue(as_of: str | None = None) -> dict:
    """One summary row per practice claim, worked with the engine: verdict, recommendation, the
    state of its deadlines and what's payable now. Drives the claims-queue dashboard. Real data
    only — the practice claims, no invented rows."""
    rows = []
    agg = {"covered": 0, "partly_covered": 0, "not_covered": 0, "need_facts": 0, "no_walk": 0}
    attention = 0
    for summary in list_claims()["claims"]:
        try:
            wf = _work(summary["id"], as_of, False, None)
        except HTTPException:
            continue
        counts = _deadline_counts(wf)
        verdict = wf.walk.verdict if wf.walk else ""
        agg[verdict if verdict in agg else "no_walk"] += 1
        escalate = wf.escalation.escalate if wf.escalation is not None else False
        if counts["overdue"] + counts["missed"] + counts["urgent"] or escalate:
            attention += 1
        rows.append({
            "id": wf.claim_id,
            "state": wf.state,
            "state_name": dl.STATE_NAMES.get(wf.state, wf.state),
            "summary": wf.summary,
            "form": summary["form"],
            "verdict": verdict,
            "verdict_label": cov.VERDICTS.get(verdict, "") if verdict else "",
            "peril": wf.walk.peril if wf.walk else "",
            "decision": audit.recommendation(wf)["decision"],
            "net_now": str(wf.settlement.net_now) if wf.settlement is not None else None,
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
def get_claim(claim_id: str, as_of: str | None = None,
              from_documents: bool = False, provider: str | None = None) -> dict:
    wf = _work(claim_id, as_of, from_documents, provider)
    return serialize.workfile_to_dict(wf)


@app.get("/api/claim/{claim_id}/letters")
def get_letters(claim_id: str, as_of: str | None = None,
                from_documents: bool = False, provider: str | None = None) -> dict:
    wf = _work(claim_id, as_of, from_documents, provider)
    return {
        "missing_documents": missing_documents_letter(wf),
        "coverage": coverage_letter(wf),
    }


# ---------------------------------------------------------------------------
# Decisions and the audit trail


class DecisionIn(BaseModel):
    decision: str
    actor: str = "unknown"
    amount: str | None = None
    reason: str = ""
    as_of: str | None = None
    from_documents: bool = False
    provider: str | None = None


@app.post("/api/claim/{claim_id}/decision")
def record_decision(claim_id: str, body: DecisionIn) -> dict:
    if body.decision not in GOLD_DECISIONS:
        raise HTTPException(status_code=422,
                            detail=f"decision must be one of {', '.join(GOLD_DECISIONS)}.")
    wf = _work(claim_id, body.as_of, body.from_documents, body.provider)
    entry = audit.record(
        audit_log_path(), wf.claim_id, body.actor, body.decision,
        audit.recommendation(wf), amount=body.amount, reason=body.reason,
    )
    return {
        "seq": entry.seq,
        "at": entry.at,
        "claim_id": entry.claim_id,
        "actor": entry.actor,
        "action": entry.action,
        "is_correction": entry.is_correction,
        "recommended": entry.recommended,
        "final": entry.final,
        "reason": entry.reason,
    }


@app.get("/api/claim/{claim_id}/audit")
def get_claim_audit(claim_id: str) -> dict:
    log_path = audit_log_path()
    entries = [e for e in audit.load_log(log_path) if e.get("claim_id") == claim_id]
    problems = audit.verify(log_path)
    return {
        "claim_id": claim_id,
        "entries": entries,
        "corrections": sum(1 for e in entries if e.get("is_correction")),
        "chain_intact": not problems,
        "problems": problems,
    }


def _read_uploads(files: list[UploadFile]) -> dict[str, str]:
    """Decode uploaded text documents to {filename: text}. Text only — a document that isn't
    valid UTF-8 (a PDF, an image) is refused with a clear message, not silently dropped."""
    if not files:
        raise HTTPException(status_code=422, detail="No documents were uploaded.")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=422, detail=f"Too many files (max {MAX_FILES}).")
    docs: dict[str, str] = {}
    total = 0
    for f in files:
        raw = f.file.read()
        total += len(raw)
        if len(raw) > MAX_FILE_BYTES:
            raise HTTPException(status_code=422, detail=f"{f.filename} is too large (max 512 KB).")
        if total > MAX_TOTAL_BYTES:
            raise HTTPException(status_code=422, detail="The documents are too large in total (max 2 MB).")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=422,
                                detail=f"{f.filename} isn't a plain-text document. Upload the notes as .txt for now "
                                       "(PDF reading comes later).")
        name = Path(f.filename or "document.txt").name
        docs[name] = text
    return docs


def _save_uploads(claim_id: str, docs: dict[str, str]) -> None:
    """Keep a local copy of what was read, for provenance. Gitignored, never committed."""
    folder = UPLOADS_DIR / claim_id
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in docs.items():
        (folder / name).write_text(text, encoding="utf-8")


@app.post("/api/claim/{claim_id}/read-documents")
async def read_documents(claim_id: str, files: list[UploadFile] = File(...),
                         as_of: str | None = None, provider: str | None = None) -> dict:
    """Read uploaded documents for a claim: pull out the facts (each quote checked against the
    document), then re-run the coverage walk with those facts. Facts typed into the claim file
    still override what's read, so an adjuster's correction wins. Calls the model provider."""
    path = _resolve(claim_id)
    claim = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    form = (claim.get("policy") or {}).get("form")
    if not form:
        raise HTTPException(status_code=422, detail="This claim has no policy form, so there's no coverage walk to run.")

    docs = _read_uploads(files)
    try:
        extraction = factreader.extract(docs, provider=provider)
    except ConfigError as e:              # e.g. no GROQ_API_KEY
        raise HTTPException(status_code=503, detail=str(e))
    except ExtractionError as e:
        raise HTTPException(status_code=502, detail=f"Could not read the documents: {e}")

    _save_uploads(claim_id, docs)

    # Deadlines and payout don't depend on the documents; reuse them, then swap in the
    # document-driven coverage walk and facts.
    wf = _work(claim_id, as_of, False, None)
    typed = {k: v for k, v in (claim.get("facts") or {}).items() if v is not None}
    merged = {**extraction.values(), **typed}
    wf.walk = cov.walk(merged, form, wf.claim_id)
    wf.extraction = extraction
    return serialize.workfile_to_dict(wf)


@app.get("/api/audit")
def get_audit() -> dict:
    """The whole decision trail, with the chain-verify result."""
    log_path = audit_log_path()
    entries = audit.load_log(log_path)
    problems = audit.verify(log_path)
    return {
        "entries": entries,
        "corrections": sum(1 for e in entries if e.get("is_correction")),
        "chain_intact": not problems,
        "problems": problems,
    }
