"""Unified, investigation-scoped storage for normalized OSINT findings."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse

from .database import get_db

_ALLOWED_ENTITY_TYPES = {"person", "domain", "ip", "email", "organization", "phone"}
_TOKEN_RE = re.compile(r"^[a-zA-Z0-9_.:-]{1,100}$")


def _text(value, field, limit, required=False):
    value = str(value or "").strip()
    if required and not value:
        raise ValueError(f"Поле «{field}» обязательно.")
    if len(value) > limit:
        raise ValueError(f"Поле «{field}» превышает лимит {limit} символов.")
    return value


def _source_url(value):
    value = _text(value, "source_url", 1000)
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("source_url должен быть корректным HTTP(S)-адресом.")
    return value


def _ensure(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS intelligence_findings (
            id TEXT PRIMARY KEY,
            investigation_id TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            module_id TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            value TEXT NOT NULL,
            summary TEXT NOT NULL DEFAULT '',
            entity_type TEXT NOT NULL DEFAULT '',
            entity_label TEXT NOT NULL DEFAULT '',
            source_name TEXT NOT NULL DEFAULT '',
            source_url TEXT NOT NULL DEFAULT '',
            observed_at TEXT NOT NULL,
            confidence REAL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            UNIQUE(investigation_id, fingerprint)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_intel_findings_investigation ON intelligence_findings(investigation_id, created_at DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_intel_findings_module ON intelligence_findings(investigation_id, module_id)")


def save_finding(data, investigation_id):
    if not isinstance(data, dict):
        raise ValueError("Ожидается JSON-объект.")
    investigation_id = _text(investigation_id, "investigation_id", 100, True)
    module_id = _text(data.get("module_id"), "module_id", 100, True)
    if not _TOKEN_RE.fullmatch(module_id):
        raise ValueError("Некорректный module_id.")
    category = _text(data.get("category") or "general", "category", 60, True).lower()
    title = _text(data.get("title") or data.get("value"), "title", 200, True)
    value = _text(data.get("value"), "value", 2000, True)
    summary = _text(data.get("summary"), "summary", 4000)
    entity_type = _text(data.get("entity_type"), "entity_type", 30).lower()
    entity_label = _text(data.get("entity_label") or value, "entity_label", 180)
    if entity_type and entity_type not in _ALLOWED_ENTITY_TYPES:
        raise ValueError("Недопустимый entity_type.")
    source_name = _text(data.get("source_name"), "source_name", 160)
    source_url = _source_url(data.get("source_url"))
    observed_at = _text(data.get("observed_at"), "observed_at", 80) or datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        confidence = float(data.get("confidence")) if data.get("confidence") is not None else None
    except (TypeError, ValueError):
        raise ValueError("confidence должен быть числом от 0 до 1.")
    if confidence is not None and not 0 <= confidence <= 1:
        raise ValueError("confidence должен быть числом от 0 до 1.")
    metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    try:
        metadata_json = json.dumps(metadata, ensure_ascii=False)
    except (TypeError, ValueError):
        raise ValueError("metadata должен содержать только JSON-совместимые значения.")
    if len(metadata_json) > 8000:
        raise ValueError("metadata превышает лимит 8000 символов.")
    basis = "\\0".join((module_id, category, value.casefold(), source_url))
    fingerprint = hashlib.sha256(basis.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db() as conn:
        _ensure(conn)
        exists = conn.execute("SELECT id FROM investigations WHERE id = ?", (investigation_id,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        existing = conn.execute(
            "SELECT id FROM intelligence_findings WHERE investigation_id = ? AND fingerprint = ?",
            (investigation_id, fingerprint),
        ).fetchone()
        conn.execute("""
            INSERT INTO intelligence_findings (
                id, investigation_id, fingerprint, module_id, category, title, value,
                summary, entity_type, entity_label, source_name, source_url,
                observed_at, confidence, metadata_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(investigation_id, fingerprint) DO UPDATE SET
                title = excluded.title, summary = excluded.summary,
                entity_type = excluded.entity_type, entity_label = excluded.entity_label,
                source_name = excluded.source_name, source_url = excluded.source_url,
                observed_at = excluded.observed_at, confidence = excluded.confidence,
                metadata_json = excluded.metadata_json
        """, (uuid.uuid4().hex, investigation_id, fingerprint, module_id, category, title, value,
              summary, entity_type, entity_label, source_name, source_url, observed_at,
              confidence, metadata_json, now))
        row = conn.execute(
            "SELECT * FROM intelligence_findings WHERE investigation_id = ? AND fingerprint = ?",
            (investigation_id, fingerprint),
        ).fetchone()
        result = dict(row)
        result["metadata"] = json.loads(result.pop("metadata_json") or "{}")
        result["created"] = existing is None
        return result


def list_findings(investigation_id, module_id=None, category=None, query=None, limit=200):
    investigation_id = _text(investigation_id, "investigation_id", 100, True)
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        limit = 200
    clauses = ["investigation_id = ?"]
    params = [investigation_id]
    for field, value in (("module_id", module_id), ("category", category)):
        clean = _text(value, field, 100)
        if clean:
            clauses.append(f"{field} = ?")
            params.append(clean)
    search = _text(query, "query", 200)
    if search:
        clauses.append("(title LIKE ? OR value LIKE ? OR summary LIKE ? OR source_name LIKE ?)")
        pattern = f"%{search}%"
        params.extend([pattern] * 4)
    params.append(limit)
    with get_db() as conn:
        _ensure(conn)
        exists = conn.execute("SELECT id FROM investigations WHERE id = ?", (investigation_id,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        rows = conn.execute(
            "SELECT * FROM intelligence_findings WHERE " + " AND ".join(clauses) +
            " ORDER BY created_at DESC LIMIT ?", params
        ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
            items.append(item)
        return {"items": items, "count": len(items), "investigation_id": investigation_id}



def list_all_findings(limit=500):
    """List normalized findings across every investigation for the central Data Center."""
    try:
        limit = max(1, min(1000, int(limit)))
    except (TypeError, ValueError):
        limit = 500
    with get_db() as conn:
        _ensure(conn)
        rows = conn.execute("""
            SELECT f.*, i.name AS investigation_name
            FROM intelligence_findings f
            LEFT JOIN investigations i ON i.id = f.investigation_id
            ORDER BY f.created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
            items.append(item)
        total = int(conn.execute("SELECT COUNT(*) FROM intelligence_findings").fetchone()[0])
        return {"items": items, "count": len(items), "total": total}


def delete_finding(finding_id, investigation_id):
    with get_db() as conn:
        _ensure(conn)
        result = conn.execute(
            "DELETE FROM intelligence_findings WHERE id = ? AND investigation_id = ?",
            (finding_id, investigation_id),
        )
        if not result.rowcount:
            raise ValueError("Результат не найден в текущем расследовании.")
    return {"deleted": True, "id": finding_id}
