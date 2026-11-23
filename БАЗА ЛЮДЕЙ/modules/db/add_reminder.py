"""Создаёт напоминание."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def add_reminder(
    person_id: int,
    reminder_type: str = "custom",
    reminder_date: str = None,
    reminder_time: str = None,
    title: str = None,
    notes: str = None,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO reminders (person_id, reminder_type, reminder_date, reminder_time, title, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (person_id, reminder_type, reminder_date, reminder_time, title, notes),
        )
        return cur.lastrowid
