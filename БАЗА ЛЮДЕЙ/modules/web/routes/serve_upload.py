"""Отдаёт загруженные файлы из data/uploads/."""
from __future__ import annotations
import os
from flask import send_from_directory
import config

def serve_upload(subdir: str, filename: str):
    return send_from_directory(os.path.join(config.UPLOAD_DIR, subdir), filename)
