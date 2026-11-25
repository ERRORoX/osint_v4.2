"""Отдаёт загруженные файлы из data/uploads/."""
from __future__ import annotations
import os
from flask import send_from_directory
import config
from modules.web.image_utils import normalize_image_orientation


def serve_upload(subdir: str, filename: str):
    response = send_from_directory(os.path.join(config.UPLOAD_DIR, subdir), filename)
    if subdir in {"photos", "avatars"}:
        # Normalize legacy files on delivery too, not only newly uploaded images.
        response.direct_passthrough = False
        content = response.get_data()
        oriented = normalize_image_orientation(content, filename)
        if oriented != content:
            response.set_data(oriented)
    return response
