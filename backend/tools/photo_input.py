"""Shared safe image input decoder for offline photo tools."""
from __future__ import annotations

import base64
import binascii
import io
from typing import Any

from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
_ALLOWED_FORMATS = {"JPEG", "PNG", "GIF", "WEBP", "BMP", "TIFF"}


def decode_image_payload(value: Any) -> Image.Image:
    """Decode strict Base64 and return a detached, validated Pillow image."""
    encoded = str(value or "").strip()
    if encoded.startswith("data:"):
        header, separator, encoded = encoded.partition(",")
        if not separator or ";base64" not in header.lower():
            raise ValueError("Некорректный Data URL изображения.")
    if not encoded:
        raise ValueError("Передайте изображение в Base64.")
    if len(encoded) > ((MAX_IMAGE_BYTES + 2) // 3) * 4 + 8:
        raise ValueError("Файл слишком большой (лимит 12 MB).")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Некорректные данные Base64.") from None
    if not raw:
        raise ValueError("Файл пустой.")
    if len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Файл слишком большой (лимит 12 MB).")

    try:
        with Image.open(io.BytesIO(raw)) as source:
            if (source.format or "").upper() not in _ALLOWED_FORMATS:
                raise ValueError("Формат изображения не поддерживается.")
            width, height = source.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Слишком большое разрешение изображения (лимит 40 мегапикселей).")
            source.seek(0)
            source.load()
            image = source.copy()
            if image.mode not in ("RGB", "L"):
                converted = image.convert("RGB")
                image.close()
                image = converted
            return image
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Файл повреждён или не является корректным изображением.") from exc
