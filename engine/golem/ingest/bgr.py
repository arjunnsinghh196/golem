"""Split an Indian standard-product wording (Bharat Griha Raksha and its kind) into addressed clauses.

The IRDAI standard wordings are laid out as "Clause A." to "Clause L.", each numbered
1. / a. / i. / a) and, in the conditions, grouped (I) to (IV). pdftotext runs many items together
on one line ("... notice i. the Policy Number, ii. Your name, ..."), so markers are found anywhere
in the text. A marker is accepted only if it is the next one in sequence: the next sibling at a
level already open, or the first child of a new level. Stray dots ("e.g.", "Rs.", a sentence
ending in a single letter) don't fit the sequence and stay as text.

Addresses read like the wording's own cross-references: B.5, C.5.f.i, G.IV.4.a.i, F.5, I.
"""

from __future__ import annotations

import re

from golem.ingest.policy import Clause

CLAUSE_HEAD = re.compile(r"Clause ([A-L])\s*[.:]\s*")
TOKEN = re.compile(r"(?<!\S)(\((?:I|II|III|IV|V|VI)\)|\d{1,2}\.|[a-z]\.|[ivx]{1,4}\.|[a-z]\)|\([ivx]{1,4}\))(?=\s)")
# A number with its dot lost ("11 Acts of terrorism"): taken only when it is the next one due.
BARE_NUM = re.compile(r"(?<!\S)(\d{1,2})(?= [A-Z])")

ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii", "xiv", "xv"]
GROUPS = ["I", "II", "III", "IV", "V", "VI"]


def _first(kind: str) -> str:
    return {"grp": "I", "num": "1", "let": "a", "rom": "i", "plet": "a"}[kind]


def _next(kind: str, v: str) -> str | None:
    if kind == "num":
        return str(int(v) + 1)
    if kind in ("let", "plet"):
        return chr(ord(v) + 1) if v < "z" else None
    seq = GROUPS if kind == "grp" else ROMAN
    i = seq.index(v) if v in seq else -1
    return seq[i + 1] if 0 <= i < len(seq) - 1 else None


def _kinds(tok: str) -> list[tuple[str, str]]:
    """The (kind, value) readings of a marker; 'i.' is a letter after 'h.' and a roman otherwise."""
    if tok.startswith("(") and tok[1:-1] in GROUPS:
        return [("grp", tok[1:-1])]
    if tok.startswith("("):
        return [("rom", tok[1:-1])]
    if tok.endswith(")"):
        return [("plet", tok[:-1])]
    v = tok[:-1]
    if v.isdigit():
        return [("num", v)]
    out = []
    if len(v) == 1:
        out.append(("let", v))
    if v in ROMAN:
        out.append(("rom", v))
    return out


def _addr(letter: str, stack: list[tuple[str, str]]) -> str:
    parts = [letter]
    for k, v in stack:
        parts.append(f"({v})" if k == "plet" else v)
    return ".".join(parts)


def _label(letter: str, stack: list[tuple[str, str]]) -> str:
    s = f"Clause {letter}"
    for k, v in stack:
        s += f" ({v})" if k == "grp" else f" {v}." if k in ("num", "let", "rom") else f" {v})"
    return s


def _accept(stack: list[tuple[str, str]], readings: list[tuple[str, str]]) -> list[tuple[str, str]] | None:
    """The new stack if this marker fits the sequence, else None."""
    for kind, v in readings:              # the next sibling at an open level
        for i in range(len(stack) - 1, -1, -1):
            if stack[i][0] == kind:
                if _next(kind, stack[i][1]) == v:
                    return stack[:i] + [(kind, v)]
                break
    for kind, v in readings:              # the first child of a level not yet open
        if v == _first(kind) and all(k != kind for k, _ in stack):
            return stack + [(kind, v)]
    return None


def _clean(raw: str, strip: list[str]) -> list[tuple[int, str]]:
    pats = [re.compile(p) for p in strip]
    out = []
    for page, text in enumerate(raw.split("\f"), start=1):
        for line in text.splitlines():
            line = " ".join(line.split())
            if line and not any(p.search(line) for p in pats):
                out.append((page, line))
    return out


def parse(raw: str, strip: list[str] | None = None) -> dict[str, Clause]:
    lines = _clean(raw, strip or [r"^\d{1,3}$"])
    text, pages = "", []                 # one string, and the page each character came from
    for page, line in lines:
        start = len(text)
        text += line + " "
        pages.append((start, page))

    def page_at(pos: int) -> int:
        p = 1
        for start, pg in pages:
            if start > pos:
                break
            p = pg
        return p

    # The table of contents lists the clause headings too; the body is the last run of them.
    heads = list(CLAUSE_HEAD.finditer(text))
    last: dict[str, re.Match] = {}
    for m in heads:
        last[m.group(1)] = m
    body = sorted(last.values(), key=lambda m: m.start())

    clauses: dict[str, Clause] = {}
    for i, m in enumerate(body):
        letter = m.group(1)
        end = body[i + 1].start() if i + 1 < len(body) else len(text)
        chunk_start = m.end()
        chunk = text[chunk_start:end]
        marks = sorted(
            [(t.start(), t.end(), t.group(1)) for t in TOKEN.finditer(chunk)]
            + [(t.start(), t.end(), t.group(1) + ".") for t in BARE_NUM.finditer(chunk)],
        )
        stack: list[tuple[str, str]] = []
        accepted: list[tuple[int, int, list[tuple[str, str]]]] = []
        for s, e, tok in marks:
            new = _accept(stack, _kinds(tok))
            if new is None:
                continue
            if tok[:-1].isdigit() and not chunk[s:e].endswith(".") and new[-1] != ("num", tok[:-1]):
                continue
            stack = new
            accepted.append((s, e, list(stack)))
        head_end = accepted[0][0] if accepted else len(chunk)
        head = chunk[:head_end].strip()
        title, _, rest = head.partition("  ")
        clauses[letter] = Clause(letter, f"Clause {letter}", head[:120], head, page_at(m.start()))
        for j, (s, e, st) in enumerate(accepted):
            nxt = accepted[j + 1][0] if j + 1 < len(accepted) else len(chunk)
            addr = _addr(letter, st)
            while addr in clauses:
                addr += "'"
            body_text = chunk[e:nxt].strip()
            c = Clause(addr, _label(letter, st), "", body_text, page_at(chunk_start + s))
            clauses[addr] = c
            parent = addr.rsplit(".", 1)[0]
            while parent not in clauses and "." in parent:
                parent = parent.rsplit(".", 1)[0]
            if parent in clauses:
                clauses[parent].children.append(addr)
    return clauses
