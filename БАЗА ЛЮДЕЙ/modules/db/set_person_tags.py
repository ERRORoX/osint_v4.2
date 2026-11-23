"""Назначает список тегов контакту."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def set_person_tags(person_id: int, tag_ids: list) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM person_tags WHERE person_id = ?", (person_id,))
        for tid in tag_ids:
            conn.execute(
                "INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)",
                (person_id, int(tid)),
            )
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
