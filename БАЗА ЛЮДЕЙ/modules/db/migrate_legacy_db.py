"""Переносит старую data.db и uploads/ в папку data/."""
from __future__ import annotations
import os
import shutil
import sqlite3
import config

def migrate_legacy_db() -> None:
    legacy = os.path.join(config.BASE_DIR, "data.db")
    if os.path.isfile(legacy):
        new_empty = True
        if os.path.isfile(config.DB_PATH):
            try:
                conn = sqlite3.connect(config.DB_PATH)
                try:
                    row = conn.execute(
                        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='people'"
                    ).fetchone()
                    if row and row[0]:
                        count = conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]
                        new_empty = count == 0
                finally:
                    conn.close()
            except Exception:
                new_empty = True
        if new_empty:
            if os.path.isfile(config.DB_PATH):
                os.remove(config.DB_PATH)
            shutil.move(legacy, config.DB_PATH)

    legacy_uploads = os.path.join(config.BASE_DIR, "uploads")
    if os.path.isdir(legacy_uploads):
        for name in os.listdir(legacy_uploads):
            src = os.path.join(legacy_uploads, name)
            dst = os.path.join(config.UPLOAD_DIR, name)
            if os.path.isdir(src):
                os.makedirs(dst, exist_ok=True)
                for f in os.listdir(src):
                    s = os.path.join(src, f)
                    d = os.path.join(dst, f)
                    if os.path.isfile(s) and not os.path.exists(d):
                        shutil.move(s, d)
