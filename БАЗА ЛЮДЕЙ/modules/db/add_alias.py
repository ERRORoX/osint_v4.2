"""Добавляет псевдоним / имя из телефонной книги."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def add_alias(person_id: int, alias: str, source: str = "phonebook") -> int:
    alias = (alias or "").strip()
    if not alias:
        return 0
    with get_connection() as conn:
        exists = conn.execute(
            "SELECT id FROM aliases WHERE person_id = ? AND alias = ? COLLATE NOCASE",
            (person_id, alias),
        ).fetchone()
        if exists:
            return exists["id"]
        cur = conn.execute(
            "INSERT INTO aliases (person_id, alias, source) VALUES (?, ?, ?)",
            (person_id, alias, source),
        )
        return cur.lastrowid
