"""Делает копию файла базы в data/backups/."""
from __future__ import annotations
import os
import shutil
from datetime import datetime
import config
from modules.db.ensure_dirs import ensure_dirs

def backup_database() -> str:
    ensure_dirs()
    if not os.path.isfile(config.DB_PATH):
        raise FileNotFoundError("База данных ещё не создана")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(config.BACKUP_DIR, f"people_{stamp}.db")
    shutil.copy2(config.DB_PATH, dest)
    return dest
