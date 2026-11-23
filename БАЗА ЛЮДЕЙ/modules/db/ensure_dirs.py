"""Создаёт папки data/, uploads/, backups/ если их нет."""
from __future__ import annotations
import os
import config

def ensure_dirs() -> None:
    os.makedirs(config.DATA_DIR, exist_ok=True)
    os.makedirs(config.UPLOAD_DIR, exist_ok=True)
    os.makedirs(config.BACKUP_DIR, exist_ok=True)
    for sub in config.MEDIA_SUBDIR.values():
        os.makedirs(os.path.join(config.UPLOAD_DIR, sub), exist_ok=True)
