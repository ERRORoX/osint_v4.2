"""Получает напоминания контакта."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def get_reminders(person_id: int = None, upcoming_only: bool = False) -> list[dict]:
    with get_connection() as conn:
        if person_id:
            query = "SELECT * FROM reminders WHERE person_id = ?"
            params = [person_id]
        else:
            query = "SELECT * FROM reminders"
            params = []

        if upcoming_only:
            query += " AND reminder_date >= date('now')"

        query += " ORDER BY reminder_date, reminder_time"

        reminders = conn.execute(query, params).fetchall()
        return [dict(r) for r in reminders]
