"""Image normalization helpers for uploaded profile media."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path


_ORIENTABLE_EXTENSIONS = {".jpg", ".jpeg", ".tif", ".tiff", ".png", ".webp"}


def normalize_image_orientation(content: bytes, filename: str) -> bytes:
    """Apply EXIF Orientation to image pixels while retaining remaining metadata.

    Images without an EXIF orientation tag, unsupported formats, and files Pillow
    cannot decode are returned byte-for-byte unchanged.
    """
    if not isinstance(content, (bytes, bytearray)) or not content:
        return content

    extension = Path(str(filename or "")).suffix.lower()
    if extension not in _ORIENTABLE_EXTENSIONS:
        return content

    try:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(content)) as image:
            exif = image.getexif()
            orientation = exif.get(274)
            if orientation in (None, 1):
                return content

            oriented = ImageOps.exif_transpose(image)
            image_format = image.format
            if not image_format:
                return content

            options = {}
            # exif_transpose removes the Orientation tag from the EXIF block while
            # keeping other tags (including GPS) in the normalized image metadata.
            exif_data = oriented.info.get("exif")
            if exif_data:
                options["exif"] = exif_data
            icc_profile = image.info.get("icc_profile")
            if icc_profile:
                options["icc_profile"] = icc_profile
            if image.info.get("dpi"):
                options["dpi"] = image.info["dpi"]

            if image_format.upper() in {"JPEG", "JPG"}:
                if oriented.mode not in {"RGB", "L"}:
                    oriented = oriented.convert("RGB")
                options.update({"quality": 95, "optimize": True})

            output = BytesIO()
            oriented.save(output, format=image_format, **options)
            return output.getvalue()
    except Exception:
        # A failed/unsupported decode must never block attaching the original file.
        return content

    return content
