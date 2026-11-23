"""Удаляет запись по id."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def delete_record(record_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
