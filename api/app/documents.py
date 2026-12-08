"""Text extraction from uploaded PDF/DOCX files (in memory, nothing written to disk)."""

from __future__ import annotations

import io
import re

import pypdf
from docx import Document

SUPPORTED = {".pdf", ".docx"}


class DocumentError(ValueError):
    pass


def extension_of(filename: str) -> str:
    return ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""


def extract_text(filename: str, data: bytes) -> str:
    ext = extension_of(filename)
    if ext not in SUPPORTED:
        raise DocumentError(f"Unsupported file type '{ext}'. Use PDF or DOCX.")
    # Check magic bytes: the extension is user-controlled.
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise DocumentError("File is not a valid PDF.")
    if ext == ".docx" and not data.startswith(b"PK"):
        raise DocumentError("File is not a valid DOCX.")

    try:
        text = _from_pdf(data) if ext == ".pdf" else _from_docx(data)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(f"Could not read {filename}: {exc.__class__.__name__}") from exc

    text = _clean(text)
    if not text:
        raise DocumentError(f"{filename} has no extractable text (scanned PDF? OCR is not supported yet).")
    return text


def _from_pdf(data: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise DocumentError("Encrypted PDFs are not supported.")
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _from_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append("\t".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _clean(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)  # collapse spaces, keep line structure
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()
