"""Список соцпрофилей контакта."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def get_social_profiles(person_id: int, conn=None) -> list[dict]:
    def _fetch(c):
        rows = c.execute(
            "SELECT * FROM social_profiles WHERE person_id = ? ORDER BY platform, id",
            (person_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    if conn is not None:
        return _fetch(conn)
    with get_connection() as c:
        return _fetch(c)
