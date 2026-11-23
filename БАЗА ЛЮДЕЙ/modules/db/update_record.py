"""Редактирует существующую запись."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def update_record(record_id: int, **fields) -> None:
    allowed = {"text", "record_date", "record_time", "category"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    sets = ", ".join(f"{k} = ?" for k in updates)
    vals = list(updates.values()) + [record_id]
    with get_connection() as conn:
        conn.execute(f"UPDATE records SET {sets} WHERE id = ?", vals)
