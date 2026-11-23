"""Получает связи контакта (как исходящие, так и входящие)."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def get_relationships(person_id: int) -> list[dict]:
    with get_connection() as conn:
        # Исходящие связи
        outgoing = conn.execute(
            """SELECT pr.*, p.name, p.phone
               FROM person_relationships pr
               JOIN people p ON p.id = pr.related_person_id
               WHERE pr.person_id = ?""",
            (person_id,),
        ).fetchall()

        # Входящие связи
        incoming = conn.execute(
            """SELECT pr.*, p.name, p.phone
               FROM person_relationships pr
               JOIN people p ON p.id = pr.person_id
               WHERE pr.related_person_id = ?""",
            (person_id,),
        ).fetchall()

        return [dict(r) for r in outgoing + incoming]
