"""Удаляет тег."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def delete_tag(tag_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
