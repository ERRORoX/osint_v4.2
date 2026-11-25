"""Добавляет соцпрофиль (VK, OK, Telegram...)."""
from __future__ import annotations

import re
from urllib.parse import urlsplit, urlunsplit

from modules.db.get_connection import get_connection


def _social_identity(title: str, url: str, raw: str, platform: str) -> str:
    source = " ".join((title or "", raw or "", url or "")).strip()
    if not source:
        return ""
    numeric = re.search(r"(?:\\bID\\s*[-:#№]?\\s*)?(\\d{7,})\\b", source, re.IGNORECASE)
    if numeric:
        return "id:" + numeric.group(1)
    handle = re.search(r"@([a-z0-9_]{3,})|(?:t\\.me|telegram\\.me)/([a-z0-9_]{3,})", source, re.IGNORECASE)
    if handle:
        return "user:" + (handle.group(1) or handle.group(2)).casefold()
    if url:
        try:
            parsed = urlsplit(url.strip())
            host = (parsed.hostname or "").casefold().removeprefix("www.")
            path = parsed.path.rstrip("/").casefold()
            if host:
                return "url:" + host + path + (("?" + parsed.query) if parsed.query else "")
        except ValueError:
            pass
    clean_title = (title or "").strip().casefold()
    if clean_title and clean_title != (platform or "").strip().casefold():
        return "name:" + clean_title
    clean_raw = (raw or "").strip().casefold()
    if clean_raw and clean_raw != (platform or "").strip().casefold():
        return "raw:" + clean_raw
    return ""


def add_social_profile(
    person_id: int,
    platform: str,
    title: str = "",
    url: str = "",
    extra: str = "",
    raw: str = "",
) -> int:
    platform = (platform or "").strip()
    title, url, extra, raw = tuple((value or "").strip() for value in (title, url, extra, raw))
    identity = _social_identity(title, url, raw or extra, platform)
    if not identity:
        raise ValueError("Пустой профиль не сохранён: добавьте ссылку, ID или имя пользователя.")

    with get_connection() as conn:
        rows = conn.execute(
            """SELECT id, title, url, raw FROM social_profiles
               WHERE person_id = ? AND lower(trim(platform)) = lower(trim(?))""",
            (person_id, platform),
        ).fetchall()
        for row in rows:
            existing = _social_identity(
                row["title"] or "", row["url"] or "", row["raw"] or "", platform
            )
            if existing and existing == identity:
                return row["id"]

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
