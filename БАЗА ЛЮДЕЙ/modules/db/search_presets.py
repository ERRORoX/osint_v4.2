"""CRUD для пресетов поиска."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def create_search_preset(name: str, search: str = "", sort: str = "updated", tag_id: int = None) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO search_presets (name, search, sort, tag_id)
               VALUES (?, ?, ?, ?)""",
            (name, search, sort, tag_id),
        )
        return cur.lastrowid


def get_search_presets() -> list[dict]:
    with get_connection() as conn:
        presets = conn.execute("SELECT * FROM search_presets ORDER BY created_at DESC").fetchall()
        return [dict(p) for p in presets]


def delete_search_preset(preset_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM search_presets WHERE id = ?", (preset_id,))
