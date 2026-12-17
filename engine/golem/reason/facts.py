"""Read a claim's documents and pull out the facts the coverage walk needs.

The model fills each fact with a value, the document it came from and a word-for-word quote.
Code then checks every quote is really in that document. A fact whose quote can't be found is
dropped, so the walk asks for it instead of relying on something the documents don't say.
Where the documents disagree, the model reports it and the fact is left for the adjuster.

    python -m golem.reason.facts data/claims/examples/tx-roof-tfpa-001.yaml [--provider=groq]

Two providers:
  groq       open model on Groq (default openai/gpt-oss-120b; GOLEM_GROQ_MODEL to change).
             Needs GROQ_API_KEY. No extra package.
  anthropic  Claude Opus 5.5. Needs `pip install anthropic` and `ant auth login` or ANTHROPIC_API_KEY.
Chosen by --provider=, else GOLEM_LLM, else Groq when only GROQ_API_KEY is set.

The documents are sent to that provider: use practice claims only until a data agreement covers
real files.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from golem import usage
from golem.cli import cli_entry
from golem.config import get_settings
from golem.errors import ConfigError, DataError, ExtractionError, GroqError
from golem.ingest.documents import document_text
from golem.log import get_logger
from golem.reason.coverage import CAUSES

log = get_logger(__name__)

# Every fact the coverage walk can use: (name, JSON type of the value, what it means).
FACTS: list[tuple[str, dict, str]] = [
    ("cause", {"enum": sorted(CAUSES)},
     "What physically caused the damage. 'rain' = rain got in; 'roof_wear' = wear, age or "
     "deterioration of the roof; 'wind'/'hail' = direct wind or hail damage."),
    ("sudden", {"type": "boolean"}, "True if one abrupt event; false if it developed over time."),
    ("wind_opening", {"type": "boolean"},
     "For rain: true if wind or hail first made an opening in the roof or a wall that the rain came through."),
    ("damaged", {"type": "array", "items": {"enum": ["dwelling", "other_structures", "personal_property"]}},
     "What was damaged."),
    ("vacant_days", {"type": "integer"}, "Days in a row the home was vacant before the loss; 0 if lived in."),
    ("intentional", {"type": "boolean"}, "True if an insured or resident caused it on purpose."),
    ("mold", {"type": "boolean"}, "True if mold is present."),
    ("asbestos", {"type": "boolean"}, "True if asbestos is in the damaged materials."),
    ("code_upgrade", {"type": "boolean"}, "True if the building code requires upgrades as part of the repair."),
    ("smoke_industrial", {"type": "boolean"}, "True if smoke came from industrial or agricultural operations."),
    ("vehicle_of_occupant", {"type": "boolean"}, "True if a damaging vehicle was owned or driven by a resident."),
    ("by_resident", {"type": "boolean"}, "For vandalism: true if done by the insured, a tenant or a long-stay guest."),
    ("ensuing", {"type": "array", "items": {"enum": ["fire", "smoke", "explosion", "theft"]}},
     "Losses that followed the first one."),
]

SYSTEM = """You read the documents in a homeowners insurance claim file and record facts for a \
licensed adjuster's coverage review. Accuracy matters more than completeness: the adjuster will \
act on what you record.

For each fact:
- Record a value only when a document states it or an inspection directly shows it. Otherwise \
use null for the value, quote and document.
- quote must be copied word for word from the document named in "document": one sentence or \
phrase, no paraphrase, no ellipsis. Code rejects any quote it can't find.
- Prefer what an inspector, adjuster or expert observed over what the policyholder reported. \
The policyholder's account is evidence too, but it is not a finding.
- If documents disagree on a fact in a way that changes its value, still give the value the \
inspection supports, and describe the disagreement in "conflicts" with both quotes.

The cause is what physically let the damage happen, not the label someone gave it. A leak \
through a worn or deteriorated roof is "roof_wear", even if the policyholder calls it storm \
damage."""


def schema() -> dict:
    def nullable(t: dict) -> dict:
        return {"anyOf": [t, {"type": "null"}]}

    props = {}
    for name, typ, desc in FACTS:
        props[name] = {
            "type": "object",
            "description": desc,
            "properties": {
                "value": nullable(typ),
                "document": nullable({"type": "string"}),
                "quote": nullable({"type": "string"}),
            },
            "required": ["value", "document", "quote"],
            "additionalProperties": False,
        }
    conflict = {
        "type": "object",
        "properties": {
            "fact": {"enum": [n for n, _, _ in FACTS]},
            "what": {"type": "string"},
            "quotes": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["fact", "what", "quotes"],
        "additionalProperties": False,
    }
    props["conflicts"] = {"type": "array", "items": conflict}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


@dataclass
class Fact:
    name: str
    value: object
    document: str
    quote: str


@dataclass
class Extraction:
    facts: dict[str, Fact] = field(default_factory=dict)
    rejected: list[str] = field(default_factory=list)   # facts dropped: quote not found
    conflicts: list[dict] = field(default_factory=list)

    def values(self) -> dict:
        return {k: f.value for k, f in self.facts.items()}


def _norm(s: str) -> str:
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_found(quote: str, text: str) -> bool:
    q = _norm(quote).strip(" \"'.,;:")
    return len(q) >= 8 and q in _norm(text)


def load_documents(folder: Path) -> dict[str, str]:
    paths = sorted(p for p in folder.glob("*") if p.suffix.lower() in (".txt", ".pdf"))
    docs = {p.name: document_text(p.name, p.read_bytes()) for p in paths}
    if not docs:
        raise ValueError(f"No .txt or .pdf documents in {folder}")
    return docs


def request(documents: dict[str, str]) -> dict:
    """The Messages API request (kept separate so tests can check it without calling the API)."""
    content = [{"type": "text", "text": f'<document name="{name}">\n{text}\n</document>'}
               for name, text in documents.items()]
    content.append({"type": "text", "text": "Record the facts from these documents."})
    return {
        "model": get_settings().anthropic_model,
        "max_tokens": 16000,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": content}],
        "output_config": {"effort": "high", "format": {"type": "json_schema", "schema": schema()}},
        # If the model declines, the API retries on a fallback model in the same call.
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
    }


def check(raw: dict, documents: dict[str, str]) -> Extraction:
    """Keep only facts whose quote is in the named document; conflicted facts go to the adjuster."""
    ex = Extraction(conflicts=list(raw.get("conflicts") or []))
    conflicted = {c["fact"] for c in ex.conflicts}
    for name, _, _ in FACTS:
        f = raw.get(name) or {}
        value = f.get("value")
        if value is None or value == []:
            continue
        doc, quote = f.get("document"), f.get("quote") or ""
        if doc not in documents or not quote_found(quote, documents[doc]):
            ex.rejected.append(f"{name}: quote not found in {doc or 'any document'}: {quote!r}")
            continue
        if name in conflicted and name != "cause":
            # The walk shouldn't decide on a disputed fact; the adjuster settles it.
            ex.rejected.append(f"{name}: documents disagree (see conflicts)")
            continue
        ex.facts[name] = Fact(name, value, doc, quote)
    return ex


# --- Providers -------------------------------------------------------------------------------
# Anthropic (Claude) or Groq (open models). Either way the answer goes through the same quote
# check, so a weaker model can miss facts but can't slip in facts the documents don't hold.
# Model ids, the endpoint and retry limits come from golem.config (see get_settings()).


def provider_name(provider: str | None = None) -> str:
    """Explicit choice, else GOLEM_LLM, else Groq when only a Groq key is set, else Anthropic."""
    cfg = get_settings()
    p = (provider or cfg.llm_provider or "").lower()
    if not p:
        p = "groq" if cfg.groq_api_key and not cfg.anthropic_api_key else "anthropic"
    if p not in ("anthropic", "groq"):
        raise ConfigError(f"Unknown provider {p!r}: use anthropic or groq")
    return p


def groq_schema(node):
    """Rewrite {"anyOf": [T, null]} as a nullable type, the form strict mode documents."""
    if isinstance(node, list):
        return [groq_schema(n) for n in node]
    if not isinstance(node, dict):
        return node
    any_of = node.get("anyOf")
    if any_of and len(any_of) == 2 and {"type": "null"} in any_of:
        t = dict(next(x for x in any_of if x != {"type": "null"}))
        if "enum" in t:
            t = {"type": ["string", "null"], "enum": t["enum"] + [None]}
        else:
            t["type"] = [t["type"], "null"]
        return {k: groq_schema(v) for k, v in t.items()} | {k: v for k, v in node.items() if k != "anyOf"}
    return {k: groq_schema(v) for k, v in node.items()}


def groq_request(documents: dict[str, str], strict: bool = True) -> dict:
    docs = "\n\n".join(f'<document name="{n}">\n{t}\n</document>' for n, t in documents.items())
    return {
        "model": get_settings().groq_model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": docs + "\n\nRecord the facts from these documents."},
        ],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "claim_facts", "strict": strict, "schema": groq_schema(schema())}},
        "reasoning_effort": "high",
        "max_completion_tokens": 16000,
        "temperature": 0,
    }


def _retry_after_seconds(e: urllib.error.HTTPError, detail: str, attempt: int, max_wait: float) -> float:
    """How long to wait before retrying a 429, from the Retry-After header, else the
    'try again in Ns' message Groq returns, else exponential backoff."""
    header = e.headers.get("Retry-After") if e.headers else None
    if header:
        try:
            return min(float(header) + 1, max_wait)
        except ValueError:
            pass
    m = re.search(r"try again in ([0-9.]+)s", detail)
    if m:
        return min(float(m.group(1)) + 1, max_wait)
    return min(2.0 ** attempt, max_wait)


def groq_post(body: dict, sleep=time.sleep) -> dict:
    """POST to Groq's chat completions endpoint with GROQ_API_KEY. Standard library only.
    A 429 (free-tier rate limit) is waited out and retried, honouring Retry-After."""
    cfg = get_settings()
    if not cfg.groq_api_key:
        raise ConfigError("Set GROQ_API_KEY to read documents with Groq (or GOLEM_LLM=anthropic).")
    req = urllib.request.Request(cfg.groq_url, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {cfg.groq_api_key}", "Content-Type": "application/json",
        "User-Agent": "golem-engine"})
    for attempt in range(cfg.groq_max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            e.close()
            if e.code == 429 and attempt < cfg.groq_max_retries:
                wait = _retry_after_seconds(e, detail, attempt, cfg.groq_max_wait)
                log.warning("groq 429 rate limit; waiting %.1fs then retrying (attempt %d/%d)",
                            wait, attempt + 1, cfg.groq_max_retries)
                sleep(wait)
                continue
            raise GroqError(e.code, detail) from None
        except urllib.error.URLError as e:
            raise ExtractionError(f"Couldn't reach Groq: {e.reason}") from None
    raise GroqError(429, "rate limit: retries exhausted")  # unreachable, for type-checkers


def _extract_groq(documents: dict[str, str], post) -> dict:
    try:
        data = post(groq_request(documents, strict=True))
    except GroqError as e:
        if e.status != 400:
            raise
        # The model may not take this schema strictly: retry best-effort; the quote check still applies.
        data = post(groq_request(documents, strict=False))
    u = data.get("usage") or {}
    usage.record("groq", get_settings().groq_model,
                 u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
    choice = (data.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "length":
        raise ExtractionError("The response was cut off before it finished.")
    text = (choice.get("message") or {}).get("content")
    if not text:
        raise ExtractionError(f"No answer in the response (finish reason {choice.get('finish_reason')}).")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise ExtractionError("The answer wasn't valid JSON.") from None


def _extract_anthropic(documents: dict[str, str], client) -> dict:
    if client is None:
        try:
            import anthropic  # imported here so the rest of the engine runs without the SDK
        except ModuleNotFoundError:
            raise ConfigError("Reading documents with Claude needs the Anthropic SDK: pip install anthropic, "
                              "then sign in with: ant auth login   (or set ANTHROPIC_API_KEY). "
                              "Or use Groq: set GROQ_API_KEY.") from None
        client = anthropic.Anthropic()
    response = client.beta.messages.create(**request(documents))
    u = getattr(response, "usage", None)
    if u is not None:
        usage.record("anthropic", get_settings().anthropic_model,
                     getattr(u, "input_tokens", 0), getattr(u, "output_tokens", 0))
    if response.stop_reason == "refusal":
        raise ExtractionError("The model declined to read these documents.")
    if response.stop_reason == "max_tokens":
        raise ExtractionError("The response was cut off before it finished.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise ExtractionError(f"No answer in the response (stop reason {response.stop_reason}).")
    return json.loads(text)


def extract(documents: dict[str, str], client=None, provider: str | None = None) -> Extraction:
    """client: an Anthropic client, or for Groq a function that posts a request body and
    returns the JSON response (tests pass stand-ins for both)."""
    chosen = provider_name(provider)
    log.info("reading %d document(s) with %s", len(documents), chosen)
    if chosen == "groq":
        raw = _extract_groq(documents, client or groq_post)
    else:
        raw = _extract_anthropic(documents, client)
    return check(raw, documents)


def load_claim_documents(path: str | Path) -> tuple[dict, dict[str, str]]:
    """Read a claim file and load the .txt documents in its documents_dir (next to the file)."""
    path = Path(path)
    claim = yaml.safe_load(path.read_text(encoding="utf-8"))
    folder = claim.get("documents_dir")
    if not folder:
        raise DataError(f"{path}: needs documents_dir, a folder of .txt documents next to it")
    return claim, load_documents(path.parent / folder)


def extract_claim_file(path: str | Path, client=None, provider: str | None = None) -> tuple[dict, Extraction]:
    claim, documents = load_claim_documents(path)
    return claim, extract(documents, client, provider)


def render(ex: Extraction) -> str:
    out = ["Facts from the documents:"]
    for f in ex.facts.values():
        out.append(f"  {f.name} = {f.value}")
        out.append(f'      {f.document}: "{f.quote}"')
    if ex.conflicts:
        out += ["", "Documents disagree:"]
        for c in ex.conflicts:
            out.append(f"  {c['fact']}: {c['what']}")
            out += [f'      "{q}"' for q in c["quotes"]]
    if ex.rejected:
        out += ["", "Not used:"] + [f"  {r}" for r in ex.rejected]
    return "\n".join(out)


@cli_entry
def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    provider = next((a.split("=", 1)[1] for a in argv if a.startswith("--provider=")), None)
    args = [a for a in argv if not a.startswith("--provider=")]
    if len(args) != 1:
        print(__doc__)
        return 2
    _, ex = extract_claim_file(args[0], provider=provider)
    print(render(ex))
    return 0


if __name__ == "__main__":
    sys.exit(main())
