"""Turn a document into a reading copy (Markdown) with page markers.

Text PDFs use pypdf. Word files use python-docx. Plain text, Markdown and HTML
are copied. Scanned PDFs and images use Docling, only when the optional OCR
feature is installed; otherwise they are reported as needing OCR.

Every reading copy starts with a header naming its source, and PDF pages are
marked `<!-- page N -->` so citations can name the PDF page.
Reading copies save tokens; quote and cite from the original.
"""
from __future__ import annotations

import html
import os
import re
from pathlib import Path

from .common import LEAD_NOTE, now

TEXT_TYPES = {".txt", ".md"}
HTML_TYPES = {".html", ".htm"}
OCR_TYPES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
SUPPORTED = {".pdf", ".docx"} | TEXT_TYPES | HTML_TYPES | OCR_TYPES
MIN_CHARS_PER_PAGE = 40  # below this, a PDF page is treated as a scan


class NeedsOCR(Exception):
    """The file has no text layer and the OCR feature is not installed."""


def _header(src: Path, method: str) -> str:
    return (f"<!-- source: {src.name}\n     converted: {now().date().isoformat()} by aitools ({method})\n"
            f"     {LEAD_NOTE} -->\n")


def _pdf_text(src: Path) -> tuple[list[str], int]:
    from pypdf import PdfReader

    reader = PdfReader(str(src))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - one bad page should not stop the file
            pages.append("")
    scanned = sum(1 for t in pages if len(t.strip()) < MIN_CHARS_PER_PAGE)
    return pages, scanned


def ocr_available() -> bool:
    try:
        import docling  # noqa: F401
        return True
    except ImportError:
        return False


def _docling(src: Path) -> str:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")  # models were fetched and hash-checked at setup
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions()
    opts.do_ocr = True
    opts.do_table_structure = True
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    doc = conv.convert(str(src)).document
    pages = sorted(doc.pages.keys()) if getattr(doc, "pages", None) else []
    if not pages:
        return doc.export_to_markdown()
    return "".join(f"\n<!-- page {p} -->\n" + doc.export_to_markdown(page_no=p) for p in pages)


def docx_text(d) -> str:
    """Paragraphs and tables in document order. Tables (wage schedules, seniority lists) become
    Markdown tables; paragraphs keep their numbers (para 1, 2, ...) as locators."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    out, n_para, n_table = [], 0, 0
    for child in d.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            n_para += 1
            text = Paragraph(child, d).text
            if text.strip():
                out.append(f"<!-- para {n_para} -->\n{text}")
        elif tag == "tbl":
            n_table += 1
            rows = []
            for row in Table(child, d).rows:
                cells, last = [], None
                for c in row.cells:
                    if c._tc is last:  # a merged cell repeats; show it once
                        continue
                    last = c._tc
                    cells.append(" ".join(c.text.split()).replace("|", "\\|"))
                rows.append("| " + " | ".join(cells) + " |")
            if rows:
                width = rows[0].count(" | ") + 1
                rows.insert(1, "|" + "---|" * width)
                out.append(f"<!-- table {n_table} -->\n" + "\n".join(rows))
    return "\n\n".join(out)


def convert_file(src: Path, use_ocr: bool | None = None) -> dict:
    """Return {"text": markdown, "method": str, "pages": int}. Raises NeedsOCR or ValueError."""
    src = Path(src)
    ext = src.suffix.lower()
    if use_ocr is None:
        use_ocr = ocr_available()
    if ext not in SUPPORTED:
        raise ValueError(f"unsupported type {ext}")
    if ext in TEXT_TYPES:
        body = src.read_text(encoding="utf-8", errors="replace")
        return {"text": _header(src, "text copy") + body, "method": "text", "pages": 0}
    if ext in HTML_TYPES:
        raw = src.read_text(encoding="utf-8", errors="replace")
        raw = re.sub(r"(?is)<(script|style).*?</\1>", "", raw)
        body = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        body = re.sub(r"[ \t]+", " ", body)
        return {"text": _header(src, "html text") + body, "method": "html", "pages": 0}
    if ext == ".docx":
        import docx

        return {"text": _header(src, "python-docx") + docx_text(docx.Document(str(src))), "method": "docx", "pages": 0}
    if ext in OCR_TYPES:
        if not use_ocr:
            raise NeedsOCR(src.name)
        return {"text": _header(src, "Docling OCR") + _docling(src), "method": "docling", "pages": 1}
    # PDF
    pages, scanned = _pdf_text(src)
    if pages and scanned * 2 > len(pages):
        if not use_ocr:
            raise NeedsOCR(src.name)
        return {"text": _header(src, "Docling OCR") + _docling(src), "method": "docling", "pages": len(pages)}
    body = "".join(f"\n<!-- page {i} -->\n{t}\n" for i, t in enumerate(pages, 1))
    return {"text": _header(src, "pypdf text layer") + body, "method": "pypdf", "pages": len(pages)}
