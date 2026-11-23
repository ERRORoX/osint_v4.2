"""Удаляет напоминание."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def delete_reminder(reminder_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
