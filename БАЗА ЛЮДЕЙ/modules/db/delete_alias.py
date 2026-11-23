"""Удаляет псевдоним."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def delete_alias(alias_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM aliases WHERE id = ?", (alias_id,))
