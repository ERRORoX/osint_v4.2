"""Возвращает список тегов контакта."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def get_person_tags(person_id: int, conn=None) -> list[dict]:
    def _fetch(c):
        rows = c.execute(
            """SELECT t.* FROM tags t
               JOIN person_tags pt ON pt.tag_id = t.id
               WHERE pt.person_id = ?
               ORDER BY t.name COLLATE NOCASE""",
            (person_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    if conn is not None:
        return _fetch(conn)
    with get_connection() as c:
        return _fetch(c)
