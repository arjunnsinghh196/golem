"""Turn a homeowners policy form into addressed clauses.

Every clause gets a stable address built from its section, any sub-heading, and its numbering,
so the coverage walk can cite exactly what it relies on and quote it:

    DEF.13                                  Definitions 13 ("Sudden and accidental")
    I.perils.3.b                            Section I – Perils Insured Against 3.b
    I.exclusions.1.b                        Section I – Exclusions 1.b
    I.coverage.extensions-of-coverage.2.a   Section I – Property Coverage, Extensions Of Coverage 2.a
    I.conditions.3.a.(6)                    Section I – Conditions 3.a(6)

    python -m golem.ingest.policy fetch tfpa-ho-2024-10     # download, check, extract, parse
    python -m golem.ingest.policy show tfpa-ho-2024-10 I.perils
"""

from __future__ import annotations

import argparse
import hashlib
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
POLICIES = ENGINE / "data" / "policies"

SECTION_SLUGS = {
    "PROPERTY COVERAGE": "coverage",
    "PERILS INSURED AGAINST": "perils",
    "EXCLUSIONS": "exclusions",
    "DEDUCTIBLES": "deductibles",
    "CONDITIONS": "conditions",
    "LIABILITY COVERAGE": "liability",
    "ADDITIONAL COVERAGES": "additional",
}

# Numbering kinds, outermost first: 1.  a.  (1)  (a)  (i)
KINDS = ["num", "let", "pnum", "plet", "rom"]
ROMANS = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"}
MARKER = re.compile(r"(?:(\d{1,2})\.|([a-z])\.|\((\d{1,2})\)|\(([a-z]{1,4})\))\s+")
FOOTER = re.compile(r"\d{0,3} ?[A-Z]{2,6} Homeowners Policy – Edition Date: [A-Za-z]+ \d{1,2}, \d{4}")


@dataclass
class Clause:
    address: str
    label: str
    title: str = ""            # a heading in capitals at the start, if any
    text: str = ""
    page: int = 1
    children: list[str] = field(default_factory=list)

    def quote(self, limit: int = 320) -> str:
        t = " ".join(p for p in (self.title, self.text) if p and not self.text.startswith(self.title))
        t = t or self.text
        return t if len(t) <= limit else t[: limit - 1].rsplit(" ", 1)[0] + " …"


def clean_lines(raw: str) -> list[tuple[int, str]]:
    """Drop page numbers and running footers; return (page, line) pairs."""
    out, page = [], 1
    for line in raw.split("\n"):
        page += line.count("\f")
        s = re.sub(r"\s+", " ", line.replace("\f", "").replace("ꞏ ", "").replace("‐", "-")).strip()
        s = FOOTER.sub("", s).strip()
        if s and not re.fullmatch(r"\d{1,3}", s):
            out.append((page, s))
    return out


def caps_prefix(s: str) -> tuple[str, str]:
    """Split a leading heading in capitals: "PROPERTY NOT COVERED. We do not cover:"."""
    if not re.match(r"[A-Z]", s):          # '"BUILDING LAWS" exclusion is ...' is a sentence
        return "", s
    toks = s.split(" ")
    n = 0
    while n < len(toks) and toks[n] and not re.search(r"[a-z]", toks[n]):
        n += 1
    words = [t for t in toks[:n] if re.search(r"[A-Z]{2,}|^[A-Z]\b", t)]
    whole_line = n == len(toks)
    one_titled = n == 1 and len(words) == 1 and re.fullmatch(r"[A-Z]{4,}[.:]", toks[0])  # "VACANCY. We ..."
    if len(words) >= 2 or (words and len(words[0]) > 3 and (whole_line or one_titled)):
        head = " ".join(toks[:n]).strip(" .,:;-–")
        if head:
            return head, " ".join(toks[n:]).strip(" -–")
    return "", s


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


class Parser:
    def __init__(self):
        self.clauses: dict[str, Clause] = {}
        self.section = ""          # e.g. "I.perils"
        self.section_label = ""
        self.sub = ""              # e.g. "extensions-of-coverage"
        self.sub_label = ""
        self.stack: list[tuple[str, str]] = []
        self.current: Clause | None = None

    # -- helpers --
    def base(self) -> str:
        return f"{self.section}.{self.sub}" if self.sub else self.section

    def add(self, addr: str, label: str, title: str, text: str, page: int) -> Clause:
        while addr in self.clauses:     # the same number used twice: keep both
            addr += "'"
        c = Clause(addr, label, title, text, page)
        self.clauses[addr] = c
        parent = addr.rsplit(".", 1)[0] if "." in addr else ""
        while parent and parent not in self.clauses and "." in parent:
            parent = parent.rsplit(".", 1)[0]
        if parent in self.clauses:
            self.clauses[parent].children.append(addr)
        self.current = c
        return c

    def append(self, text: str):
        if self.current is not None:
            self.current.text = f"{self.current.text} {text}".strip()

    # -- lines --
    def feed(self, page: int, line: str):
        m = re.fullmatch(r"SECTION (I AND II|II|I) [–-] (.+)", line)
        if m:
            num = m.group(1).replace(" AND ", "-")
            name = m.group(2).strip()
            self.section = f"{num}.{SECTION_SLUGS.get(name, slug(name))}"
            self.section_label = f"Section {m.group(1)} – {name.title()}"
            self.sub, self.stack = "", []
            self.add(self.section, self.section_label, "", "", page)
            return
        if line in ("DEFINITIONS", "AGREEMENT"):
            self.section = "DEF" if line == "DEFINITIONS" else "AGREEMENT"
            self.section_label = line.title()
            self.sub, self.stack = "", []
            self.add(self.section, self.section_label, "", "", page)
            return

        if not MARKER.match(line):
            head, rest = caps_prefix(line)
            heading_ok = self.section not in ("", "AGREEMENT", "DEF")
            if head and heading_ok and not head.startswith(("THIS ", "IMPORTANT")):
                self.sub, self.sub_label, self.stack = slug(head), head.title(), []
                self.add(self.base(), f"{self.section_label}, {self.sub_label}", head, rest, page)
            else:
                self.append(line)
            return

        # One or more markers at the start: "1. a. personal property ...", "(3) (a) protect ..."
        rest = line
        while (m := MARKER.match(rest)):
            num, let, pnum, plet = m.groups()
            if num:
                kind, val = "num", num
            elif let:
                kind, val = "let", let
            elif pnum:
                kind, val = "pnum", pnum
            else:
                in_roman = any(k == "rom" for k, _ in self.stack)
                starts_roman = plet == "i" and not any(k == "plet" and v == "h" for k, v in self.stack)
                kind, val = ("rom", plet) if plet in ROMANS and (in_roman or starts_roman) else ("plet", plet)
            while self.stack and KINDS.index(self.stack[-1][0]) >= KINDS.index(kind):
                self.stack.pop()
            self.stack.append((kind, val))
            rest = rest[m.end():]
            if MARKER.match(rest) and len(self.stack) < 5:
                # "1. a. personal property": the outer item carries no text of its own.
                self._add_item("", page)
                continue
            self._add_item(rest, page)

    def _add_item(self, text: str, page: int):
        parts = "".join(v if k == "num" else f".{v}" if k == "let" else f"({v})" for k, v in self.stack)
        addr = self.base() + "." + ".".join(v if k in ("num", "let") else f"({v})" for k, v in self.stack)
        label = (f"{self.section_label}, {self.sub_label} " if self.sub else f"{self.section_label} ") + parts
        title, _ = caps_prefix(text)
        self.add(addr, label, title, text, page)


def parse(raw: str) -> dict[str, Clause]:
    p = Parser()
    started = False
    for page, line in clean_lines(raw):
        if not started:
            # Skip the jacket and the table of contents: start at the first real heading after it.
            started = line == "AGREEMENT" and page > 1
            if not started:
                continue
        # An inline first item: "b. Our Duties After Loss: (1) Within 15 days ..."
        for part in re.sub(r":\s+(\(1\)|1\.)\s+", r":\n\1 ", line).split("\n"):
            p.feed(page, part)
    return collapse_lone_headings(p.clauses)


def collapse_lone_headings(clauses: dict[str, Clause]) -> dict[str, Clause]:
    """A section whose only child is one sub-heading ("SECTION I – PERILS INSURED AGAINST" then
    "COVERAGE A ... AND COVERAGE B ...") reads better without it: I.perils.3.b, not
    I.perils.coverage-a-dwelling-and-coverage-b-perso.3.b. The heading text moves to the section."""
    for sec in [a for a in clauses if a.count(".") == 1 and a.split(".")[0] in ("I", "II", "I-II")]:
        kids = clauses[sec].children
        if len(kids) != 1 or not clauses[kids[0]].title:
            continue
        lone = kids[0]
        head = clauses.pop(lone)
        clauses[sec].title, clauses[sec].text = head.title, head.text
        renamed = {}
        for a in list(clauses):
            if a.startswith(lone + "."):
                c = clauses.pop(a)
                c.address = sec + a[len(lone):]
                c.label = c.label.replace(f", {head.title.title()}", "")
                c.children = [sec + k[len(lone):] for k in c.children]
                renamed[c.address] = c
        clauses[sec].children = [sec + k[len(lone):] for k in head.children]
        clauses.update(renamed)
    return clauses


# --- Files ---------------------------------------------------------------------------------

def index() -> dict[str, dict]:
    return {f["id"]: f for f in yaml.safe_load((POLICIES / "index.yaml").read_text(encoding="utf-8"))}


def paths(form_id: str) -> tuple[Path, Path, Path]:
    f = index()[form_id]
    d = POLICIES / f["state"].lower()
    return d / f"{form_id}.pdf", d / f"{form_id}.txt", d / f"{form_id}.clauses.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(form_id: str) -> dict[str, Clause]:
    """Download (if missing), check the checksum, extract the text and parse it."""
    f = index()[form_id]
    pdf, txt, js = paths(form_id)
    pdf.parent.mkdir(parents=True, exist_ok=True)
    if not pdf.exists():
        req = urllib.request.Request(f["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            pdf.write_bytes(r.read())
    got = sha256(pdf)
    if got != f["sha256"]:
        raise SystemExit(f"{pdf.name}: checksum {got} does not match the index. The issuer may have "
                         "published a new edition: read it, then add it to index.yaml as a new form.")
    exe = shutil.which("pdftotext")
    if not exe:
        raise SystemExit("pdftotext not found. It comes with Git for Windows (mingw64/bin) or poppler-utils.")
    subprocess.run([exe, "-enc", "UTF-8", str(pdf), str(txt)], check=True)
    if f.get("kind") == "endorsement":
        # An endorsement's clauses and their words live in golem/rules/endorsements/; the text
        # extracted here is what tests check those words against.
        return {}
    if f.get("parser") == "bgr":
        from golem.ingest import bgr  # noqa: PLC0415  (bgr imports Clause from here)
        clauses = bgr.parse(txt.read_text(encoding="utf-8"), f.get("strip"))
    else:
        clauses = parse(txt.read_text(encoding="utf-8"))
    js.write_text(json.dumps({a: asdict(c) for a, c in clauses.items()}, indent=1), encoding="utf-8")
    return clauses


def load(form_id: str) -> dict[str, Clause] | None:
    """The parsed form, or None if it hasn't been fetched on this machine."""
    _, _, js = paths(form_id)
    if not js.exists():
        return None
    return {a: Clause(**c) for a, c in json.loads(js.read_text(encoding="utf-8")).items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("fetch").add_argument("form")
    s = sp.add_parser("show")
    s.add_argument("form")
    s.add_argument("prefix", nargs="?", default="")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        c = fetch(a.form)
        print(f"{a.form}: {len(c)} clauses")
        return 0
    clauses = load(a.form)
    if clauses is None:
        print(f"Not fetched yet. Run: python -m golem.ingest.policy fetch {a.form}")
        return 1
    for addr, clause in clauses.items():
        if addr == a.prefix or addr.startswith(a.prefix + ".") or not a.prefix:
            print(f"{addr:44} {clause.quote(90)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
