"""Счётчики: контакты, записи, медиа, теги."""
from __future__ import annotations
from modules.db.get_connection import get_connection

def get_stats() -> dict:
    with get_connection() as conn:
        return {
            "people": conn.execute("SELECT COUNT(*) AS c FROM people").fetchone()["c"],
            "records": conn.execute("SELECT COUNT(*) AS c FROM records").fetchone()["c"],
            "media": conn.execute("SELECT COUNT(*) AS c FROM media").fetchone()["c"],
            "tags": conn.execute("SELECT COUNT(*) AS c FROM tags").fetchone()["c"],
        }
