"""Список всех тегов с числом контактов."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def get_all_tags() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT t.*, COUNT(pt.person_id) AS person_count
               FROM tags t
               LEFT JOIN person_tags pt ON pt.tag_id = t.id
               GROUP BY t.id
               ORDER BY t.name COLLATE NOCASE"""
        ).fetchall()
        return [dict(r) for r in rows]
