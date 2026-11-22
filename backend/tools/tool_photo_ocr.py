"""Offline OCR tool backed by Tesseract."""
from __future__ import annotations

import os
import re
import shutil
from typing import Any

from PIL import Image
from .base import ToolBase
from .photo_input import decode_image_payload

_RE_EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
_RE_URL = re.compile(r"\bhttps?://[^\s<>()\"']+\b", re.I)
_RE_PHONE = re.compile(r"\b(?:\+?\d[\d\s().-]{7,}\d)\b")
_TESSERACT_HINT = (
    "Tesseract не найден. Установите пакеты (Debian/Ubuntu/Kali): "
    "sudo apt install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-rus "
    "или задайте путь: export TESSERACT_CMD=/usr/bin/tesseract"
)


def _resolve_tesseract_cmd() -> str | None:
    env = (os.environ.get("TESSERACT_CMD") or "").strip()
    if env and os.path.isfile(env):
        return env
    found = shutil.which("tesseract")
    if found and os.path.isfile(found):
        return found
    for path in ("/usr/bin/tesseract", "/usr/local/bin/tesseract", "/snap/bin/tesseract", "/opt/homebrew/bin/tesseract"):
        if os.path.isfile(path):
            return path
    return None


class ToolPhotoOCR(ToolBase):
    @property
    def tool_id(self) -> str:
        return "photo-ocr"

    @property
    def name(self) -> str:
        return "Фото: OCR (офлайн)"

    @property
    def description(self) -> str:
        return "Распознавание текста на изображении (Tesseract)."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            import pytesseract
        except Exception as exc:
            return {"success": False, "error": f"pytesseract не установлен: {exc}"}
        tess = _resolve_tesseract_cmd()
        if not tess:
            return {"success": False, "error": _TESSERACT_HINT}
        pytesseract.pytesseract.tesseract_cmd = tess

        try:
            image = decode_image_payload(params.get("image_base64") or params.get("imageBase64"))
        except ValueError as exc:
            return {"success": False, "error": str(exc)}

        lang = str(params.get("lang") or "eng+rus").strip()
        if not re.fullmatch(r"[A-Za-z_+.-]{1,32}", lang):
            image.close()
            return {"success": False, "error": "Некорректный код языков OCR."}
        try:
            text = pytesseract.image_to_string(image, lang=lang, timeout=45) or ""
        except Exception as exc:
            err = str(exc).strip()
            if "tesseract" in err.lower() and ("not installed" in err.lower() or "path" in err.lower() or "not found" in err.lower()):
                return {"success": False, "error": f"{_TESSERACT_HINT} (детали: {err})"}
            return {"success": False, "error": f"OCR ошибка: {exc}"}
        finally:
            image.close()

        text_norm = "\n".join(line.rstrip() for line in text.splitlines()).strip()[:30000]
        return {
            "success": True,
            "fullText": text_norm,
            "emails": sorted({m.group(0) for m in _RE_EMAIL.finditer(text_norm)})[:80],
            "urls": sorted({m.group(0) for m in _RE_URL.finditer(text_norm)})[:80],
            "phones": sorted({m.group(0) for m in _RE_PHONE.finditer(text_norm)})[:80],
            "addresses": [],
            "names": [],
            "brands": [],
            "lang": lang,
            "source": "Tesseract OCR (offline)",
        }
