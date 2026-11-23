"""Создаёт новый тег (или возвращает id существующего)."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def create_tag(name: str, color: str = "#3b82f6") -> int:
    name = (name or "").strip()
    if not name:
        raise ValueError("Укажите название тега")
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM tags WHERE name = ? COLLATE NOCASE", (name,)
        ).fetchone()
        if existing:
            return existing["id"]
        cur = conn.execute("INSERT INTO tags (name, color) VALUES (?, ?)", (name, color))
        return cur.lastrowid
