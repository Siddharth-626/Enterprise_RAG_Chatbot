"""Document parsers for PDF, DOCX, TXT, and Markdown files."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import markdown
from docx import Document as DocxDocument
from PyPDF2 import PdfReader

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class ParsedPage:
    page_number: int
    text: str


@dataclass
class ParsedDocument:
    filename: str
    pages: list[ParsedPage] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages)


# ── Individual parsers ──────────────────────────────────────

def _parse_pdf(content: bytes, filename: str) -> ParsedDocument:
    reader = PdfReader(io.BytesIO(content))
    pages: list[ParsedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(ParsedPage(page_number=idx, text=text))
    logger.info("parsed_pdf", filename=filename, pages=len(pages))
    return ParsedDocument(filename=filename, pages=pages)


def _parse_docx(content: bytes, filename: str) -> ParsedDocument:
    doc = DocxDocument(io.BytesIO(content))
    # DOCX doesn't have true page numbers; treat entire doc as page 1.
    full = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    pages = [ParsedPage(page_number=1, text=full)] if full else []
    logger.info("parsed_docx", filename=filename, paragraphs=len(doc.paragraphs))
    return ParsedDocument(filename=filename, pages=pages)


def _parse_txt(content: bytes, filename: str) -> ParsedDocument:
    text = content.decode("utf-8", errors="replace")
    pages = [ParsedPage(page_number=1, text=text)] if text.strip() else []
    return ParsedDocument(filename=filename, pages=pages)


def _parse_markdown(content: bytes, filename: str) -> ParsedDocument:
    raw = content.decode("utf-8", errors="replace")
    # Strip HTML tags produced by the markdown lib for clean text chunks.
    html = markdown.markdown(raw)
    import re
    clean = re.sub(r"<[^>]+>", " ", html)
    pages = [ParsedPage(page_number=1, text=clean)] if clean.strip() else []
    return ParsedDocument(filename=filename, pages=pages)


# ── Dispatcher ──────────────────────────────────────────────

_PARSERS: dict[str, callable] = {
    ".pdf": _parse_pdf,
    ".docx": _parse_docx,
    ".txt": _parse_txt,
    ".md": _parse_markdown,
}

SUPPORTED_EXTENSIONS = set(_PARSERS.keys())


def parse_document(content: bytes, filename: str) -> ParsedDocument:
    ext = Path(filename).suffix.lower()
    parser = _PARSERS.get(ext)
    if parser is None:
        raise ValueError(f"Unsupported file extension '{ext}'. Supported: {SUPPORTED_EXTENSIONS}")
    return parser(content, filename)
