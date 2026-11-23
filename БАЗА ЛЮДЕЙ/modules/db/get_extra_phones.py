"""Список дополнительных телефонов контакта."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def get_extra_phones(person_id: int, conn=None) -> list[dict]:
    def _fetch(c):
        rows = c.execute(
            "SELECT * FROM extra_phones WHERE person_id = ? ORDER BY id",
            (person_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    if conn is not None:
        return _fetch(conn)
    with get_connection() as c:
        return _fetch(c)
