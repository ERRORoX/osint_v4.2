"""Extract searchable text from locally archived evidence files."""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .attachment_store import get_attachment
from .database import get_db

MAX_EXTRACTED_CHARS = 500_000
MAX_PDF_PAGES = 40


def _ensure_index(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS attachment_text_index (
            attachment_id TEXT PRIMARY KEY,
            investigation_id TEXT,
            extracted_text TEXT NOT NULL DEFAULT '',
            extractor TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',
            error_text TEXT NOT NULL DEFAULT '',
            indexed_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_attachment_text_case ON attachment_text_index(investigation_id)")


def _ocr_image(data: bytes, lang: str = "eng+rus") -> str:
    from PIL import Image
    import pytesseract

    with Image.open(io.BytesIO(data)) as image:
        image.load()
        if image.width * image.height > 45_000_000:
            image.thumbnail((7000, 7000))
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        return pytesseract.image_to_string(image, lang=lang, timeout=90) or ""


def _extract_pdf(data: bytes) -> tuple[str, str]:
    import fitz

    doc = fitz.open(stream=data, filetype="pdf")
    chunks = []
    used_ocr = False
    try:
        for page_number in range(min(len(doc), MAX_PDF_PAGES)):
            page = doc.load_page(page_number)
            text = page.get_text("text") or ""
            if len(text.strip()) < 25:
                try:
                    import pytesseract
                    from PIL import Image
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    text = pytesseract.image_to_string(image, lang="eng+rus", timeout=90) or ""
                    used_ocr = True
                except Exception:
                    pass
            if text.strip():
                chunks.append(text)
            if sum(map(len, chunks)) >= MAX_EXTRACTED_CHARS:
                break
    finally:
        doc.close()
    return "\n".join(chunks), "pymupdf+ocr" if used_ocr else "pymupdf"


def _extract_pptx(data: bytes) -> str:
    from pptx import Presentation
    deck = Presentation(io.BytesIO(data))
    parts = []
    for slide in deck.slides:
        for shape in slide.shapes:
            if getattr(shape, 'has_text_frame', False) and shape.text:
                parts.append(shape.text)
            if getattr(shape, 'has_table', False):
                for row in shape.table.rows:
                    parts.append(' | '.join(cell.text for cell in row.cells))
    return '\n'.join(parts)
def _extract_docx(data: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs if p.text]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def _extract_xlsx(data: bytes) -> str:
    from openpyxl import load_workbook
    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    parts = []
    try:
        for sheet in workbook.worksheets:
            parts.append("[Лист] " + sheet.title)
            for row in sheet.iter_rows(values_only=True):
                values = [str(value) for value in row if value is not None]
                if values:
                    parts.append(" | ".join(values))
                if sum(map(len, parts)) >= MAX_EXTRACTED_CHARS:
                    break
    finally:
        workbook.close()
    return "\n".join(parts)


def _extract_odt(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        xml = archive.read("content.xml")
    root = ElementTree.fromstring(xml)
    return "\n".join(text.strip() for text in root.itertext() if text.strip())


def _extract_text(data: bytes, suffix: str) -> tuple[str, str]:
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}:
        return _ocr_image(data), "tesseract"
    if suffix == ".pdf":
        return _extract_pdf(data)
    if suffix == ".docx":
        return _extract_docx(data), "python-docx"
    if suffix == ".pptx":
        return _extract_pptx(data), "python-pptx"
    if suffix == ".xlsx":
        return _extract_xlsx(data), "openpyxl"
    if suffix in {".odt", ".ods"}:
        return _extract_odt(data), "odf-xml"
    if suffix in {".txt", ".csv", ".json", ".html", ".xml", ".eml", ".log", ".md"}:
        return data.decode("utf-8", errors="replace"), "utf-8"
    return "", "unsupported"


def index_attachment(attachment_id: str) -> dict:
    """Index one saved attachment. Failures are stored as status, not raised to uploader."""
    item = get_attachment(attachment_id)
    try:
        data = Path(item["path"]).read_bytes()
        text, extractor = _extract_text(data, Path(item["original_name"]).suffix.lower())
        text = re.sub(r"\x00", "", text)
        text = re.sub(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)", "[MASKED_PAYMENT_NUMBER]", text)
        text = re.sub(r"(?i)\b(CVV|CVC|security code)\s*[:#-]?\s*\d{3,4}\b", r"\1 [REDACTED]", text)
        text = text[:MAX_EXTRACTED_CHARS]
        status = "indexed" if text.strip() else ("empty" if extractor != "unsupported" else "unsupported")
        error = ""
    except Exception as exc:
        text, extractor, status = "", "error", "error"
        error = f"{type(exc).__name__}: {exc}"[:500]
    with get_db() as conn:
        _ensure_index(conn)
        conn.execute("""
            INSERT INTO attachment_text_index
                (attachment_id, investigation_id, extracted_text, extractor, status, error_text, indexed_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(attachment_id) DO UPDATE SET
                investigation_id=excluded.investigation_id,
                extracted_text=excluded.extracted_text,
                extractor=excluded.extractor,
                status=excluded.status,
                error_text=excluded.error_text,
                indexed_at=datetime('now')
        """, (attachment_id, item.get("investigation_id"), text, extractor, status, error))
    return {"attachment_id": attachment_id, "status": status, "extractor": extractor, "characters": len(text), "error": error}


def index_pending_attachments(limit: int = 100) -> dict:
    with get_db() as conn:
        _ensure_index(conn)
        rows = conn.execute("""
            SELECT a.id FROM data_attachments a
            LEFT JOIN attachment_text_index i ON i.attachment_id=a.id
            WHERE i.attachment_id IS NULL OR i.status IN ('error', 'pending')
            ORDER BY a.created_at DESC LIMIT ?
        """, (max(1, min(500, int(limit))),)).fetchall()
    results = [index_attachment(row["id"]) for row in rows]
    return {"processed": len(results), "results": results}
