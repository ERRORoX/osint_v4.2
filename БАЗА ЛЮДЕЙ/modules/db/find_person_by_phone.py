"""Находит контакт по основному или дополнительному телефону."""
from __future__ import annotations

from typing import Optional

from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def find_person_by_phone(phone: str) -> Optional[int]:
    norm = normalize_phone(phone)
    if not norm:
        return None
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM people WHERE phone = ?", (norm,)).fetchone()
        if row:
            return row["id"]
        extra = conn.execute(
            "SELECT person_id FROM extra_phones WHERE phone = ?", (norm,)
        ).fetchone()
        if extra:
            return extra["person_id"]
    return None
