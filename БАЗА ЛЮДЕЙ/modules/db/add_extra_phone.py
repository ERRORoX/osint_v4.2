"""Добавляет дополнительный номер к контакту."""
from __future__ import annotations

from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def add_extra_phone(person_id: int, phone: str, label: str = "") -> int:
    norm = normalize_phone(phone)
    if len(norm) < 10:
        raise ValueError("Некорректный телефон")
    with get_connection() as conn:
        main = conn.execute("SELECT phone FROM people WHERE id = ?", (person_id,)).fetchone()
        if main and main["phone"] == norm:
            return 0
        exists = conn.execute(
            "SELECT id FROM extra_phones WHERE person_id = ? AND phone = ?",
            (person_id, norm),
        ).fetchone()
        if exists:
            return exists["id"]
        cur = conn.execute(
            "INSERT INTO extra_phones (person_id, phone, label) VALUES (?, ?, ?)",
            (person_id, norm, (label or "").strip()),
        )
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
        return cur.lastrowid
