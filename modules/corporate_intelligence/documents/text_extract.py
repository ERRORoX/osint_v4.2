"""Small optional document text extractor; never executes embedded content."""
from __future__ import annotations
from pathlib import Path

def extract_text(path: str, max_chars: int = 1_000_000) -> str:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".txt":
        return file_path.read_text(encoding="utf-8", errors="replace")[:max_chars]
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("Optional dependency pypdf is required for PDF extraction.") from exc
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)[:max_chars]
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("Optional dependency python-docx is required for DOCX extraction.") from exc
        doc = Document(str(file_path))
        return "\n".join(p.text for p in doc.paragraphs)[:max_chars]
    if suffix in {".xlsx", ".xlsm"}:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise RuntimeError("Optional dependency openpyxl is required for XLSX extraction.") from exc
        workbook = load_workbook(str(file_path), read_only=True, data_only=True)
        rows = []
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows(values_only=True):
                rows.append(" | ".join("" if value is None else str(value) for value in row))
                if sum(map(len, rows)) >= max_chars:
                    break
        return "\n".join(rows)[:max_chars]
    raise ValueError(f"Unsupported document format: {suffix}")
