"""Добавляет запись о медиафайле в базу."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def add_media(person_id: int, media_type: str, filename: str, original_name: str, caption: str = "") -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO media (person_id, media_type, filename, original_name, caption)
               VALUES (?, ?, ?, ?, ?)""",
            (person_id, media_type, filename, original_name, caption),
        )
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
        return cur.lastrowid
