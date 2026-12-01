"""Selectable-text and bounded OCR extraction for user-supplied PDF pages."""
from __future__ import annotations

import io

MAX_OCR_PAGES = 40
OCR_TIMEOUT_SECONDS = 20


def extract_pdf_pages(document, fitz_module, *, max_ocr_pages=MAX_OCR_PAGES):
    """Return page text, using local Tesseract OCR only when a page has no text.

    OCR is deliberately bounded: at most 40 scanned pages per import, with a
    per-page timeout. No document content is sent to a remote service.
    """
    result = {
        "pages": [],
        "ocr_pages": 0,
        "ocr_attempted": 0,
        "ocr_failed": 0,
        "ocr_skipped_limit": 0,
        "ocr_error": None,
    }
    for page_number, page in enumerate(document, start=1):
        try:
            page_text = (page.get_text("text", sort=True) or "").strip()
        except TypeError:
            page_text = (page.get_text("text") or "").strip()
        used_ocr = False
        if not page_text:
            if result["ocr_attempted"] >= max_ocr_pages:
                result["ocr_skipped_limit"] += 1
                result["pages"].append({"page": page_number, "text": "", "ocr": False})
                continue
            result["ocr_attempted"] += 1
            try:
                import pytesseract
                from PIL import Image

                languages = pytesseract.get_languages(config="")
                if "rus" in languages and "eng" in languages:
                    language = "rus+eng"
                elif "rus" in languages:
                    language = "rus"
                elif "eng" in languages:
                    language = "eng"
                else:
                    raise RuntimeError("Tesseract не содержит языковых пакетов rus или eng.")

                pixmap = page.get_pixmap(matrix=fitz_module.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pixmap.tobytes("png")))
                page_text = (pytesseract.image_to_string(
                    image, lang=language, config="--psm 6",
                    timeout=OCR_TIMEOUT_SECONDS,
                ) or "").strip()
                used_ocr = bool(page_text)
                if used_ocr:
                    result["ocr_pages"] += 1
                else:
                    result["ocr_failed"] += 1
            except Exception as exc:
                result["ocr_failed"] += 1
                if result["ocr_error"] is None:
                    message = str(exc).strip()
                    if "tesseract" in message.lower() and ("not found" in message.lower() or "no such file" in message.lower()):
                        result["ocr_error"] = "Для OCR не установлен Tesseract OCR. Установи tesseract-ocr и языковые пакеты rus/eng."
                    elif "rus" in message.lower() or "eng" in message.lower() or "traineddata" in message.lower():
                        result["ocr_error"] = "Для OCR нужны языковые данные Tesseract: rus и/или eng."
                    else:
                        result["ocr_error"] = "OCR не смог обработать одну или несколько страниц: " + (message[:240] or type(exc).__name__)
        result["pages"].append({
            "page": page_number,
            "text": page_text,
            "ocr": used_ocr,
        })
    return result
