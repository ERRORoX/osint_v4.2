"""Удаляет медиафайл из базы и с диска."""
from __future__ import annotations
import os
import config
from modules.db.get_connection import get_connection

def delete_media(media_id: int) -> None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM media WHERE id = ?", (media_id,)).fetchone()
        if not row:
            return
        path = os.path.join(config.UPLOAD_DIR, config.MEDIA_SUBDIR[row["media_type"]], row["filename"])
        conn.execute("DELETE FROM media WHERE id = ?", (media_id,))
        if os.path.exists(path):
            os.remove(path)
