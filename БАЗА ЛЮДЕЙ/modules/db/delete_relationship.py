"""Удаляет связь между контактами."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def delete_relationship(relationship_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM person_relationships WHERE id = ?", (relationship_id,))
