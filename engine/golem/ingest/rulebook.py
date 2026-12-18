"""Turn the N-400 (naturalization) rulebook into addressed, citable clauses.

The eligibility walk cites the law the way an officer would, and quotes it word for word. So every
primary source — the statute (INA, as codified in 8 U.S.C.), the regulation (8 CFR), the USCIS
Policy Manual, and the official Form N-400 instructions — is parsed into clauses with a stable
address and a human citation:

    ina-316.a              INA 316(a) [8 U.S.C. 1427(a)]  — the general requirements
    ina-312.b.2.B          INA 312(b)(2)(B)               — the 55/15 English exception
    8cfr-316.5.c.1.i       8 CFR 316.5(c)(1)(i)           — a 6-to-12-month absence
    8cfr-334.2.b           8 CFR 334.2(b)                 — the 90-day early-filing rule
    pm-12-d-4.A            12 USCIS-PM D.4(A)             — the physical-presence requirement
    n400-instr.continuous-residence   the N-400 instructions, "Continuous Residence"

Like the policy-form parser (golem/ingest/policy.py), the downloaded bytes stay out of git; an index
(data/sources/uscis/index.yaml) records where each came from and its sha256, so anyone can fetch the
same bytes and the checksum proves they match. We never hand-type legal text.

    python -m golem.ingest.rulebook fetch-all         # download, check, parse every source
    python -m golem.ingest.rulebook show 8cfr-316.5   # print one source (or one address prefix)
    python -m golem.ingest.rulebook dump              # every address + citation, across sources
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

ENGINE = Path(__file__).resolve().parents[2]
SOURCES = ENGINE / "data" / "sources" / "uscis"
CITED_FIXTURE = ENGINE / "tests" / "fixtures" / "n400_cited_clauses.json"

# Roman numerals used as sub-clause markers in the statute and regulation.
ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
         "xi", "xii", "xiii", "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"}

# Marker nesting, outermost first. The INA and the CFR disagree on whether an uppercase letter or a
# lowercase roman numeral is the deeper level, so each gets its own order.
ORDER_USC = ["low", "num", "up", "rom"]   # (a) (1) (A) (i)
ORDER_CFR = ["low", "num", "rom", "up"]   # (a) (1) (i) (A)


@dataclass
class Clause:
    address: str                 # e.g. "8cfr-316.5.c.1.i"
    cite: str                    # e.g. "8 CFR 316.5(c)(1)(i)"
    source: str = ""             # the index id this came from
    heading: str = ""            # a short heading, if the source gives one
    text: str = ""
    children: list[str] = field(default_factory=list)

    def quote(self, limit: int = 420) -> str:
        t = " ".join(p for p in (self.heading, self.text) if p).strip()
        t = re.sub(r"\s+", " ", t)
        return t if len(t) <= limit else t[: limit - 1].rsplit(" ", 1)[0] + " …"


def _classify(tok: str, stack: list[tuple[str, str]]) -> str:
    """Which nesting level a marker token belongs to."""
    if tok.isdigit():
        return "num"
    if tok.isupper():
        return "up"
    if tok in ROMAN and stack and stack[-1][0] in ("num", "up", "rom"):
        return "rom"
    return "low"


class Builder:
    """Places parenthesized-marker clauses into a tree, keeping a running stack so sibling and
    child markers that arrive in separate paragraphs still nest correctly. Shared by the statute
    and the regulation parsers; they differ only in the nesting order and how a line is split."""

    def __init__(self, prefix: str, source: str, order: list[str], cite_root: str):
        self.prefix = prefix
        self.source = source
        self.order = order
        self.cite_root = cite_root
        self.clauses: dict[str, Clause] = {}
        self.stack: list[tuple[str, str]] = []
        self.current: Clause | None = None
        self.clauses[prefix] = Clause(prefix, cite_root, source)
        self.current = self.clauses[prefix]

    def _cite(self) -> str:
        return self.cite_root + "".join(f"({v})" for _, v in self.stack)

    def _place(self, heading: str, text: str) -> None:
        addr = self.prefix + "".join(f".{v}" for _, v in self.stack)
        c = self.clauses.get(addr)
        if c is None:
            c = Clause(addr, self._cite(), self.source, heading.strip(), text.strip())
            self.clauses[addr] = c
            parent = addr.rsplit(".", 1)[0]
            if parent in self.clauses and addr not in self.clauses[parent].children:
                self.clauses[parent].children.append(addr)
        else:
            if heading and not c.heading:
                c.heading = heading.strip()
            if text:
                c.text = f"{c.text} {text}".strip()
        self.current = c

    def marker(self, tok: str, rest: str, is_heading: bool) -> None:
        kind = _classify(tok, self.stack)
        k = self.order.index(kind)
        while self.stack and self.order.index(self.stack[-1][0]) >= k:
            self.stack.pop()
        self.stack.append((kind, tok))
        self._place(rest if is_heading else "", "" if is_heading else rest)

    def append(self, text: str) -> None:
        if self.current is not None and text.strip():
            self.current.text = f"{self.current.text} {text.strip()}".strip()


_LEADING = re.compile(r"^\(([0-9]{1,2}|[A-Za-z]{1,5})\)\s*")
# An inline digit enumerator in the statute: "...the applicant, (1) immediately ... , (2) has ...
# , and (3) during ...". Only counts where it opens a new clause — right after a comma, semicolon,
# colon, the word "and"/"or", or an em-dash — never a mid-sentence cross-reference like "(1)".
_INLINE_NUM = re.compile(r"\((\d{1,2})\)\s")
_ENUM_LEAD = re.compile(r"(?:[,;:\u2014]|\b(?:and|or))\s*$")


def _inline_cuts(text: str) -> list[re.Match[str]]:
    return [m for m in _INLINE_NUM.finditer(text)
            if m.start() == 0 or _ENUM_LEAD.search(text[: m.start()])]


def _feed_line(b: Builder, line: str, is_heading: bool, inline_numbers: bool) -> None:
    """Consume any leading parenthesized markers, then the remaining text (optionally splitting it
    on inline digit enumerators, as the INA runs (1)(2)(3) inside one subsection paragraph)."""
    consumed = False
    while (m := _LEADING.match(line)):
        tok = m.group(1)
        line = line[m.end():]
        nxt = _LEADING.match(line)
        if nxt or (is_heading and not line):
            b.marker(tok, "", is_heading)   # an outer marker that only carries sub-markers
            consumed = True
            continue
        if inline_numbers and not is_heading:
            _feed_segments(b, tok, line)
        else:
            b.marker(tok, line, is_heading)
        return
    if not consumed:
        if inline_numbers and not is_heading:
            _feed_segments(b, None, line)
        elif line.strip():
            b.append(line)


def _feed_segments(b: Builder, lead_tok: str | None, text: str) -> None:
    """Place `text` under an optional leading marker, then split any inline (1)(2)(3) enumerators
    into numbered children of that marker's level."""
    cuts = _inline_cuts(text)
    if lead_tok is not None:
        head = text[: cuts[0].start()] if cuts else text
        b.marker(lead_tok, head, False)
    elif cuts:
        b.append(text[: cuts[0].start()])
    else:
        b.append(text)
        return
    for i, m in enumerate(cuts):
        end = cuts[i + 1].start() if i + 1 < len(cuts) else len(text)
        b.marker(m.group(1), text[m.end():end], False)


# --- per-source parsers --------------------------------------------------------------------------

def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).replace("\u00a0", " ").strip()


def parse_usc(raw: str, source: str, ina: str) -> dict[str, Clause]:
    """An INA section from its GPO HTML granule. Subsection letters come as <h4 subsection-head>;
    deeper markers are inline. Only the enacted text (the `statute` field) is kept — not the source
    credit or the editorial notes."""
    m = re.search(r"field-start:statute(.*?)field-end:statute", raw, re.S)
    body = m.group(1) if m else raw
    b = Builder(f"ina-{ina}", source, ORDER_USC, f"INA {ina}")
    sec = re.search(r'<h3 class="section-head">(.*?)</h3>', raw, re.S)
    if sec:
        b.clauses[b.prefix].heading = _clean(sec.group(1)).lstrip("§ ").split(".", 1)[-1].strip()
    for mm in re.finditer(r'<(h4|p)[^>]*class="([^"]*)"[^>]*>(.*?)</\1>', body, re.S):
        tag, cls, inner = mm.group(1), mm.group(2), _clean(mm.group(3))
        if not inner:
            continue
        if tag == "h4" and "subsection-head" in cls:
            _feed_line(b, inner, is_heading=True, inline_numbers=False)
        elif tag == "p" and "statutory-body" in cls:
            _feed_line(b, inner, is_heading=False, inline_numbers=True)
    return b.clauses


def parse_cfr(raw: str, source: str, part: str) -> dict[str, Clause]:
    """A Title 8 CFR part from the eCFR versioner XML. Each <DIV8 TYPE="SECTION"> is a section; its
    <P> paragraphs carry the markers, which eCFR joins with an em-dash (e.g. (c)...—(1)...—(i))."""
    out: dict[str, Clause] = {}
    for div in re.finditer(r'<DIV8 N="([^"]+)"[^>]*>(.*?)</DIV8>', raw, re.S):
        num, inner = div.group(1), div.group(2)
        head = re.search(r"<HEAD>(.*?)</HEAD>", inner, re.S)
        b = Builder(f"8cfr-{num}", source, ORDER_CFR, f"8 CFR {num}")
        if head:
            b.clauses[b.prefix].heading = _clean(head.group(1)).lstrip("§ ").split(" ", 1)[-1].rstrip(".")
        for pm in re.finditer(r"<P>(.*?)</P>", inner, re.S):
            text = _clean(pm.group(1))
            if not text:
                continue
            # split an em-dash that is immediately followed by a marker onto its own line
            for part_line in re.sub(r"\u2014(?=\((?:\d{1,2}|[A-Za-z]{1,5})\))", "\u2014\n", text).split("\n"):
                part_line = part_line.strip().rstrip("\u2014").strip()
                if part_line:
                    _feed_line(b, part_line, is_heading=False, inline_numbers=False)
        out.update(b.clauses)
    return out


_PM_SECTION = re.compile(r"^([A-Z])\.\s+(.*)$")       # "A. Physical Presence Requirement"
_PM_SUB = re.compile(r"^(\d{1,2})\.\s+(.*)$")          # "1. Absence of More than 6 Months ..."


def parse_policy_manual(raw: str, source: str, citation: str) -> dict[str, Clause]:
    """A USCIS Policy Manual chapter from its public HTML page. The substantive guidance is in the
    lettered sections (A, B, ...) and their numbered subsections; each paragraph becomes a clause so
    the walk can quote the exact sentence (e.g. the one that says 913 days)."""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", raw, re.S)
    start = h1.end() if h1 else 0
    end = len(raw)
    for marker in (r"Footnotes", r"Resources", r"Appendices", r"Updates"):
        mm = re.search(rf"<h2[^>]*>\s*{marker}\b", raw[start:])
        if mm:
            end = min(end, start + mm.start())
    region = raw[start:end]

    prefix = source   # e.g. pm-12-d-4
    clauses: dict[str, Clause] = {prefix: Clause(prefix, citation, source,
                                                 _clean(h1.group(1)) if h1 else "")}
    sec = ""      # current lettered section, e.g. "A"
    sub = ""      # current numbered subsection, e.g. "1"
    counter: dict[str, int] = {}

    def base() -> str:
        a = prefix + (f".{sec}" if sec else "")
        return a + (f".{sub}" if sub else "")

    def cite_for(a: str) -> str:
        tail = a[len(prefix):].strip(".")
        return citation + "".join(f"({p})" for p in tail.split(".")) if tail else citation

    def add(addr: str, heading: str, text: str) -> None:
        clauses[addr] = Clause(addr, cite_for(addr), source, heading, text)
        parent = addr.rsplit(".", 1)[0]
        if parent in clauses and addr not in clauses[parent].children:
            clauses[parent].children.append(addr)

    for mm in re.finditer(r"<(h2|h3|h4|p)[^>]*>(.*?)</\1>", region, re.S):
        tag, text = mm.group(1), _clean(mm.group(2))
        if not text:
            continue
        if tag == "h2":
            ms = _PM_SECTION.match(text)
            if not ms:
                continue
            sec, sub = ms.group(1), ""
            add(base(), ms.group(2), "")
        elif tag == "h3" and sec:
            msub = _PM_SUB.match(text)
            if not msub:
                continue
            sub = msub.group(1)
            add(base(), msub.group(2), "")
        elif tag == "p":
            counter[base()] = counter.get(base(), 0) + 1
            add(f"{base()}.p{counter[base()]}", "", text)
    return clauses


def parse_instructions(text: str, source: str, citation: str) -> dict[str, Clause]:
    """The Form N-400 instructions, from pdftotext output. The table of contents gives the exact
    section titles; the body is split on those titles. pdftotext sometimes repeats a line from an
    overlapping text layer, so consecutive duplicate lines are dropped."""
    lines = [ln.rstrip() for ln in text.split("\n")]
    headings: list[str] = []
    for ln in lines:
        toc = re.match(r"^(.*?[A-Za-z?)])[_.\u2024\u2027 ]{3,}\s*\d{1,3}\s*$", ln.strip())
        if toc:
            h = toc.group(1).strip()
            if h and h not in headings:
                headings.append(h)
    hset = set(headings)

    prefix = source
    clauses: dict[str, Clause] = {prefix: Clause(prefix, citation, source,
                                                 "Instructions for Application for Naturalization")}
    cur: Clause | None = None
    started = False
    prev = ""
    for ln in lines:
        s = re.sub(r"\s+", " ", ln).strip()
        if not s or s == prev:
            prev = s
            continue
        prev = s
        if s in hset:
            started = True
            addr = f"{prefix}.{_slug(s)}"
            clauses[addr] = Clause(addr, f"{citation} — {s}", source, s, "")
            clauses[prefix].children.append(addr)
            cur = clauses[addr]
        elif started and cur is not None:
            cur.text = f"{cur.text} {s}".strip()
    return clauses


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48].strip("-")


# --- files ---------------------------------------------------------------------------------------

def index() -> dict[str, dict]:
    data = yaml.safe_load((SOURCES / "index.yaml").read_text(encoding="utf-8"))
    return {s["id"]: s for s in data}


def _src_path(meta: dict) -> Path:
    ext = {"usc": "html", "policy_manual": "html", "cfr": "xml", "form_instructions": "pdf"}[meta["kind"]]
    return SOURCES / f"{meta['id']}.{ext}"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _download(meta: dict, dest: Path) -> None:
    req = urllib.request.Request(meta["url"], headers={
        "User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip, deflate"})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            import gzip
            data = gzip.decompress(data)
    dest.write_bytes(data)


def _raw_text(meta: dict, path: Path) -> str:
    if meta["kind"] == "form_instructions":
        exe = shutil.which("pdftotext")
        if not exe:
            raise SystemExit("pdftotext not found. It comes with Git for Windows (mingw64/bin) or poppler-utils.")
        txt = path.with_suffix(".txt")
        subprocess.run([exe, "-enc", "UTF-8", "-layout", str(path), str(txt)], check=True)
        return txt.read_text(encoding="utf-8")
    return path.read_bytes().decode("utf-8", errors="replace")


def _parse(meta: dict, raw: str) -> dict[str, Clause]:
    kind = meta["kind"]
    if kind == "usc":
        return parse_usc(raw, meta["id"], meta["ina"])
    if kind == "cfr":
        return parse_cfr(raw, meta["id"], meta["part"])
    if kind == "policy_manual":
        return parse_policy_manual(raw, meta["id"], meta["citation"])
    if kind == "form_instructions":
        return parse_instructions(raw, meta["id"], meta["citation"])
    raise ValueError(f"unknown source kind {kind!r}")


def fetch(source_id: str) -> dict[str, Clause]:
    """Download (if missing), verify the checksum, extract the text and parse one source."""
    meta = index()[source_id]
    path = _src_path(meta)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        _download(meta, path)
    got = sha256(path)
    if got != meta["sha256"]:
        raise SystemExit(
            f"{path.name}: checksum {got} does not match the index. The source may have been "
            f"re-published: read the new text, then update index.yaml (and re-check the map).")
    clauses = _parse(meta, _raw_text(meta, path))
    (SOURCES / f"{source_id}.clauses.json").write_text(
        json.dumps({a: asdict(c) for a, c in clauses.items()}, indent=1), encoding="utf-8")
    return clauses


def fetch_all() -> dict[str, Clause]:
    out: dict[str, Clause] = {}
    for sid in index():
        out.update(fetch(sid))
    return out


def load(source_id: str) -> dict[str, Clause] | None:
    js = SOURCES / f"{source_id}.clauses.json"
    if not js.exists():
        return None
    return {a: Clause(**c) for a, c in json.loads(js.read_text(encoding="utf-8")).items()}


def load_all() -> dict[str, Clause] | None:
    """Every parsed clause across all sources, or None unless *every* indexed source has been
    fetched on this machine. Returning a partial dict would make the integrity test (AgainstSources)
    report the clauses of the un-fetched sources as missing — a confusing failure that looks like a
    broken citation map rather than an incomplete fetch."""
    out: dict[str, Clause] = {}
    for sid in index():
        c = load(sid)
        if c is None:
            return None
        out.update(c)
    return out or None


def write_cited_fixture() -> int:
    """Rebuild the committed CI fixture of the clauses the N-400 map cites, from whatever sources are
    fetched on this machine. Only citations whose source is present are written; their source ids go
    under "covers" so the offline test checks exactly those and leaves the rest to AgainstSources.
    Run after `fetch-all` (ideally with every source reachable) whenever the citation map changes."""
    from golem.reason.eligibility import load_map, map_clauses  # lazy: eligibility imports this module
    cited = sorted(map_clauses(load_map()))
    have: dict[str, Clause] = {}
    for sid in index():
        c = load(sid)
        if c:
            have.update(c)
    clauses = {a: {"cite": have[a].cite, "quote": have[a].quote()} for a in cited if a in have}
    covers = sorted({a.split(".", 1)[0] for a in clauses})
    out = {"_note": ("CI fixture: the cited N-400 clauses from sources reachable offline. Regenerate "
                     "with: python -m golem.ingest.rulebook cited-fixture. Citations whose source id "
                     "is not under \"covers\" are verified only by the sources-gated AgainstSources "
                     "test, because those hosts block automated fetches."),
           "covers": covers, "clauses": clauses}
    CITED_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    CITED_FIXTURE.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return len(clauses)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("fetch").add_argument("source")
    sp.add_parser("fetch-all")
    sp.add_parser("cited-fixture")
    s = sp.add_parser("show")
    s.add_argument("prefix")
    sp.add_parser("dump")
    a = ap.parse_args(argv)

    if a.cmd == "fetch":
        print(f"{a.source}: {len(fetch(a.source))} clauses")
        return 0
    if a.cmd == "fetch-all":
        for sid in index():
            print(f"{sid}: {len(fetch(sid))} clauses")
        return 0
    if a.cmd == "cited-fixture":
        print(f"{write_cited_fixture()} cited clauses -> {CITED_FIXTURE}")
        return 0
    clauses = load_all()
    if clauses is None:
        print("Nothing fetched yet. Run: python -m golem.ingest.rulebook fetch-all")
        return 1
    if a.cmd == "dump":
        for addr, clause in clauses.items():
            print(f"{addr:26} {clause.cite}")
        return 0
    for addr, clause in clauses.items():
        if addr == a.prefix or addr.startswith(a.prefix):
            print(f"{addr:26} [{clause.cite}] {clause.quote(90)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
