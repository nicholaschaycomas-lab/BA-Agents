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

        d = docx.Document(str(src))
        paras = [f"<!-- para {i} -->\n{p.text}" for i, p in enumerate(d.paragraphs, 1) if p.text.strip()]
        return {"text": _header(src, "python-docx") + "\n\n".join(paras), "method": "docx", "pages": 0}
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
