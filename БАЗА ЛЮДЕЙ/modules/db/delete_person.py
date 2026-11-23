"""Удаляет контакт и его медиафайлы с диска."""
from __future__ import annotations
import os
import config
from modules.db.get_connection import get_connection

def delete_person(person_id: int) -> None:
    with get_connection() as conn:
        media_rows = conn.execute(
            "SELECT filename, media_type FROM media WHERE person_id = ?", (person_id,)
        ).fetchall()
        conn.execute("DELETE FROM people WHERE id = ?", (person_id,))
    for m in media_rows:
        path = os.path.join(config.UPLOAD_DIR, config.MEDIA_SUBDIR[m["media_type"]], m["filename"])
        if os.path.exists(path):
            os.remove(path)
