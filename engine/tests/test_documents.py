"""Reading claim documents to text: PDFs via pypdf, .txt via UTF-8, everything else refused.

The PDFs here are built in-memory (no binary fixtures in the repo) so the test shows exactly what
text goes in."""

import unittest

from golem.errors import DataError
from golem.ingest.documents import document_text, extract_pdf_text, is_pdf


def make_pdf(text: str | None) -> bytes:
    """A minimal, valid single-page PDF. `text` None -> a page with no text (a 'scanned' PDF)."""
    stream = b"" if text is None else b"BT /F1 24 Tf 72 700 Td (" + text.encode("latin-1") + b") Tj ET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += str(i).encode() + b" 0 obj\n" + body + b"\nendobj\n"
    xref_pos = len(out)
    n = len(objs) + 1
    out += b"xref\n0 " + str(n).encode() + b"\n0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += b"trailer\n<< /Size " + str(n).encode() + b" /Root 1 0 R >>\nstartxref\n"
    out += str(xref_pos).encode() + b"\n%%EOF"
    return bytes(out)


class DocumentText(unittest.TestCase):
    def test_reads_plain_text(self):
        self.assertEqual(document_text("note.txt", b"supply line burst"), "supply line burst")

    def test_reads_a_pdf(self):
        pdf = make_pdf("Supply line burst under the sink")
        self.assertIn("Supply line burst under the sink", document_text("loss.pdf", pdf))

    def test_detects_pdf_by_magic_bytes_even_if_misnamed(self):
        pdf = make_pdf("Hello claim")
        self.assertTrue(is_pdf("notes.txt", pdf))               # magic bytes win
        self.assertIn("Hello claim", document_text("notes.txt", pdf))

    def test_scanned_pdf_with_no_text_is_refused(self):
        with self.assertRaises(DataError):
            extract_pdf_text(make_pdf(None))

    def test_corrupt_pdf_is_refused(self):
        with self.assertRaises(DataError):
            extract_pdf_text(b"%PDF-1.4 not really a pdf")

    def test_binary_that_is_neither_is_refused(self):
        with self.assertRaises(DataError):
            document_text("logo.png", b"\x89PNG\r\n\x1a\n\x00\x01")


if __name__ == "__main__":
    unittest.main()
