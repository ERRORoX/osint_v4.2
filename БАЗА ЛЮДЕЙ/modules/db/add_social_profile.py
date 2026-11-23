"""Добавляет соцпрофиль (VK, OK, Telegram...) к контакту."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def add_social_profile(
    person_id: int,
    platform: str,
    title: str = "",
    url: str = "",
    extra: str = "",
    raw: str = "",
) -> int:
    with get_connection() as conn:
        # не дублируем тот же url/platform
        if url:
            exists = conn.execute(
                "SELECT id FROM social_profiles WHERE person_id = ? AND platform = ? AND url = ?",
                (person_id, platform, url),
            ).fetchone()
            if exists:
                return exists["id"]
        cur = conn.execute(
            """INSERT INTO social_profiles (person_id, platform, title, url, extra, raw)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (person_id, platform, title, url, extra, raw),
        )
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
        return cur.lastrowid
