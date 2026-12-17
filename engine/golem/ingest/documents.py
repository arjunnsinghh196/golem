"""Read an uploaded or on-disk claim document to plain text.

Claim documents arrive as `.txt` or as PDFs (a carrier's loss notice, an estimate, an inspection
report). This turns either into the text the fact extractor reads. PDF text is pulled with `pypdf`
(pure Python, in the `web` extra) — no system binary, unlike the one-off `pdftotext` step that
ingests the policy *forms* (golem/ingest/policy.py).

A scanned PDF with no text layer can't be read here (OCR is out of scope); it's refused with a clear
message rather than returning an empty document the model would then "read" facts out of nothing.
"""

from __future__ import annotations

from golem.errors import DataError

PDF_MAGIC = b"%PDF-"


def is_pdf(filename: str, raw: bytes) -> bool:
    """A PDF by its name or its magic bytes — so a mislabelled upload is still handled correctly."""
    return filename.lower().endswith(".pdf") or raw[:5] == PDF_MAGIC


def extract_pdf_text(raw: bytes) -> str:
    """The text of a PDF, pages joined. Raises DataError if pypdf is missing, the file won't parse,
    or it has no text layer (a scan)."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError:
        raise DataError("reading PDFs needs pypdf; install the web extra (pip install '.[web]').") from None

    import io

    try:
        reader = PdfReader(io.BytesIO(raw))
        pages = [page.extract_text() or "" for page in reader.pages]
    except (PdfReadError, ValueError, OSError) as e:
        raise DataError(f"couldn't read the PDF: {e}") from None

    text = "\n".join(pages).strip()
    if not text:
        raise DataError("this PDF has no text layer (it looks scanned); OCR isn't supported — "
                        "upload a text-based PDF or the notes as .txt.")
    return text


def document_text(filename: str, raw: bytes) -> str:
    """The plain text of one claim document, from a PDF or a UTF-8 text file. Raises DataError when
    it is neither."""
    if is_pdf(filename, raw):
        return extract_pdf_text(raw)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise DataError("not a plain-text (.txt) or PDF document.") from None
