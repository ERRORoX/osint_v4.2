"""Удаляет дополнительный номер."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def delete_extra_phone(phone_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM extra_phones WHERE id = ?", (phone_id,))
