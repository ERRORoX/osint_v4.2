"""Local inbox for structured data packages prepared in ChatGPT.

Packages are stored in the canonical OSINT Panel SQLite database. This inbox
keeps imported material separate from People profiles until the user reviews it.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone

from .database import get_db

MAX_RECORDS = 5000
MAX_TEXT = 2_000_000
_FORBIDDEN_KEYS = re.compile(
    r"(password|passwd|secret|access.?token|refresh.?token|api.?key|private.?key|"
    r"cvv|cvc|pin|card.?number|магнитн|парол|секрет|токен|ключ.?доступа)",
    re.IGNORECASE,
)


def _ensure(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS assistant_imports (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            format TEXT NOT NULL DEFAULT 'json',
            record_count INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL,
            payload_sha256 TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_assistant_imports_created ON assistant_imports(created_at DESC)")


def _check_forbidden_keys(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            if _FORBIDDEN_KEYS.search(str(key)):
                raise ValueError("Пакет содержит поле с паролем, секретом или платёжными реквизитами: " + path + "." + str(key))
            _check_forbidden_keys(child, path + "." + str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _check_forbidden_keys(child, path + "[" + str(index) + "]")


def create_assistant_import(package):
    if not isinstance(package, dict):
        raise ValueError("Ожидается JSON-объект пакета импорта.")
    if package.get("format") != "osint-assistant-import" or package.get("version") != 1:
        raise ValueError("Неизвестный формат. Ожидается osint-assistant-import версии 1.")
    source = str(package.get("source") or "ChatGPT").strip()[:120]
    title = str(package.get("title") or "Импорт из ChatGPT").strip()[:200]
    source_format = str(package.get("source_format") or "json").lower()
    if source_format not in {"json", "pdf"}:
        raise ValueError("Поддерживаются только JSON и PDF.")
    records = package.get("records")
    if not isinstance(records, list) or not records or len(records) > MAX_RECORDS:
        raise ValueError("В пакете должно быть от 1 до 5000 записей.")
    if not source or not title or any(not isinstance(item, dict) for item in records):
        raise ValueError("Источник, название и объектная структура каждой записи обязательны.")
    _check_forbidden_keys(records)
    payload = json.dumps(records, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    if len(payload.encode("utf-8")) > MAX_TEXT:
        raise ValueError("Размер распакованных данных превышает 2 МБ.")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    import_id = digest[:32]
    with get_db() as conn:
        _ensure(conn)
        existing = conn.execute(
            "SELECT id, source, title, format, record_count, created_at FROM assistant_imports WHERE payload_sha256=?",
            (digest,),
        ).fetchone()
        if existing:
            return {"duplicate": True, **dict(existing)}
        conn.execute("""
            INSERT INTO assistant_imports
            (id, source, title, format, record_count, payload_json, payload_sha256, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (import_id, source, title, source_format, len(records), payload, digest, now))
    return {"id": import_id, "source": source, "title": title, "format": source_format,
            "record_count": len(records), "created_at": now, "duplicate": False}


def list_assistant_imports(limit=100):
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        limit = 100
    with get_db() as conn:
        _ensure(conn)
        rows = conn.execute("""
            SELECT id, source, title, format, record_count, payload_sha256, created_at
            FROM assistant_imports ORDER BY created_at DESC LIMIT ?
        """, (limit,)).fetchall()
    return {"items": [dict(row) for row in rows], "count": len(rows)}


def get_assistant_import(import_id):
    with get_db() as conn:
        _ensure(conn)
        row = conn.execute("SELECT * FROM assistant_imports WHERE id=?", (str(import_id),)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["records"] = json.loads(item.pop("payload_json"))
    return item
