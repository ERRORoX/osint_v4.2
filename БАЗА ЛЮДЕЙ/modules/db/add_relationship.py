"""Создаёт связь между двумя контактами."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def add_relationship(
    person_id: int,
    related_person_id: int,
    relationship_type: str = "related",
    notes: str = "",
) -> int:
    if person_id == related_person_id:
        raise ValueError("Нельзя создать связь контакта с самим собой")

    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO person_relationships (person_id, related_person_id, relationship_type, notes)
               VALUES (?, ?, ?, ?)""",
            (person_id, related_person_id, relationship_type, notes),
        )
        return cur.lastrowid
