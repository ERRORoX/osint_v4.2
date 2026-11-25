"""Утилиты обработки загружаемых изображений."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path


def normalize_image_orientation(content: bytes, filename: str) -> bytes:
    """Apply EXIF Orientation to image pixels so browsers show the correct rotation."""
    extension = Path(str(filename or "")).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}:
        return content
    try:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(content)) as image:
            if not image.getexif().get(274):
                return content
            oriented = ImageOps.exif_transpose(image)
            output = BytesIO()
            image_format = image.format or {
                ".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG",
                ".webp": "WEBP", ".tif": "TIFF", ".tiff": "TIFF", ".bmp": "BMP",
            }.get(extension, "JPEG")
            options = {}
            if image.info.get("icc_profile"):
                options["icc_profile"] = image.info["icc_profile"]
            if image_format.upper() in {"JPEG", "JPG"}:
                if oriented.mode not in {"RGB", "L"}:
                    oriented = oriented.convert("RGB")
                options.update({"quality": 95, "optimize": True})
            oriented.save(output, format=image_format, **options)
            return output.getvalue()
    except Exception:
        # Keep the original upload if Pillow cannot decode an uncommon image variant.
        return content
