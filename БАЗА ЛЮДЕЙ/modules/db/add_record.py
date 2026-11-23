"""Добавляет текстовую запись к контакту."""
from __future__ import annotations
from typing import Optional
from modules.db.get_connection import get_connection

def add_record(
    person_id: int,
    text: str,
    record_date: Optional[str] = None,
    record_time: Optional[str] = None,
    category: str = "info",
    raw_text: Optional[str] = None,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO records (person_id, text, record_date, record_time, category, raw_text)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (person_id, text, record_date, record_time, category, raw_text),
        )
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
        return cur.lastrowid
