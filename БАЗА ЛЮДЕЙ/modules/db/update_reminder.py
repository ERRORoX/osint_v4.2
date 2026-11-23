"""Обновляет напоминание."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def update_reminder(
    reminder_id: int,
    is_completed: bool = None,
    reminder_date: str = None,
    reminder_time: str = None,
    title: str = None,
    notes: str = None,
) -> None:
    updates = {}
    if is_completed is not None:
        updates["is_completed"] = 1 if is_completed else 0
    if reminder_date is not None:
        updates["reminder_date"] = reminder_date
    if reminder_time is not None:
        updates["reminder_time"] = reminder_time
    if title is not None:
        updates["title"] = title
    if notes is not None:
        updates["notes"] = notes

    if not updates:
        return

    sets = ", ".join(f"{k} = ?" for k in updates)
    vals = list(updates.values()) + [reminder_id]

    with get_connection() as conn:
        conn.execute(f"UPDATE reminders SET {sets} WHERE id = ?", vals)
