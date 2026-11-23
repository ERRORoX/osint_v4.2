"""Проверяет, разрешён ли формат файла для photo/voice/video."""
from __future__ import annotations
import config

def allowed_file(filename: str, media_type: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in config.ALLOWED_MEDIA.get(media_type, set())
