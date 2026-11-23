"""People Intelligence storage backed by the central OSINT Panel SQLite database."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from .database import get_db


def init_people_schema() -> None:
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT,
            full_name TEXT NOT NULL,
            birth_date TEXT DEFAULT '',
            city TEXT DEFAULT '',
            country TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_people_case_name ON people(investigation_id, full_name);
        CREATE TABLE IF NOT EXISTS person_identifiers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            kind TEXT NOT NULL,
            value TEXT NOT NULL,
            normalized_value TEXT NOT NULL,
            source_url TEXT DEFAULT '',
            confidence TEXT NOT NULL DEFAULT 'unverified',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            UNIQUE(person_id, kind, normalized_value)
        );
        CREATE INDEX IF NOT EXISTS idx_person_identifiers_lookup ON person_identifiers(kind, normalized_value);
        CREATE TABLE IF NOT EXISTS person_relationships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            related_person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            relationship_type TEXT NOT NULL DEFAULT 'related',
            notes TEXT DEFAULT '',
            source_url TEXT DEFAULT '',
            confidence TEXT NOT NULL DEFAULT 'unverified',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            CHECK(person_id <> related_person_id),
            UNIQUE(person_id, related_person_id, relationship_type)
        );
        CREATE INDEX IF NOT EXISTS idx_person_relationships_case ON person_relationships(investigation_id);
        CREATE TABLE IF NOT EXISTS person_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            investigation_id TEXT,
            source_type TEXT NOT NULL DEFAULT 'manual',
            source_url TEXT DEFAULT '',
            source_note TEXT DEFAULT '',
            confidence TEXT NOT NULL DEFAULT 'unverified',
            observed_at TEXT DEFAULT '',
            attachment_id TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_person_sources_person ON person_sources(person_id);
        """)


def _clean(value, limit=2000):
    return str(value or "").strip()[:limit]


def _safe_url(value):
    value = _clean(value, 1500)
    try:
        parsed = urlparse(value)
        return value if parsed.scheme in ("http", "https") and parsed.netloc else ""
    except ValueError:
        return ""


def _normalize(kind, value):
    value = _clean(value, 500)
    if kind == "email":
        return value.casefold()
    if kind == "phone":
        return re.sub(r"[^0-9+]", "", value)
    return re.sub(r"\s+", " ", value).casefold()


def list_people(investigation_id=None, query="", limit=200):
    limit = max(1, min(int(limit or 200), 500))
    query = _clean(query, 160)
    with get_db() as conn:
        params = []
        where = []
        if investigation_id:
            where.append("p.investigation_id = ?")
            params.append(investigation_id)
        if query:
            like = f"%{query}%"
            where.append("""(p.full_name LIKE ? OR p.city LIKE ? OR p.country LIKE ?
                OR EXISTS (SELECT 1 FROM person_identifiers i WHERE i.person_id=p.id AND i.value LIKE ?))""")
            params.extend([like, like, like, like])
        sql = """SELECT p.*,
            (SELECT COUNT(*) FROM person_identifiers i WHERE i.person_id=p.id) AS identifier_count,
            (SELECT COUNT(*) FROM person_relationships r WHERE r.person_id=p.id OR r.related_person_id=p.id) AS relationship_count
            FROM people p"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY p.updated_at DESC, p.id DESC LIMIT ?"
        params.append(limit)
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def get_person(person_id, investigation_id=None):
    with get_db() as conn:
        params = [int(person_id)]
        sql = "SELECT * FROM people WHERE id = ?"
        if investigation_id:
            sql += " AND investigation_id = ?"
            params.append(investigation_id)
        row = conn.execute(sql, params).fetchone()
        if not row:
            return None
        person = dict(row)
        person["identifiers"] = [dict(r) for r in conn.execute(
            "SELECT * FROM person_identifiers WHERE person_id=? ORDER BY kind, id", (person_id,)
        ).fetchall()]
        person["sources"] = [dict(r) for r in conn.execute(
            "SELECT * FROM person_sources WHERE person_id=? ORDER BY id DESC", (person_id,)
        ).fetchall()]
        person["relationships"] = [dict(r) for r in conn.execute(
            """SELECT r.*, p.full_name AS related_name FROM person_relationships r
               JOIN people p ON p.id=r.related_person_id
               WHERE r.person_id=? AND (? IS NULL OR r.investigation_id=?)
               ORDER BY r.id DESC""", (person_id, investigation_id, investigation_id)
        ).fetchall()]
        return person


def create_person(data, investigation_id=None):
    data = data if isinstance(data, dict) else {}
    name = _clean(data.get("full_name"), 180)
    if len(name) < 2:
        raise ValueError("Укажите ФИО или имя не короче двух символов.")
    confidence = data.get("confidence") if data.get("confidence") in ("confirmed", "probable", "unverified") else "unverified"
    identifiers = data.get("identifiers") if isinstance(data.get("identifiers"), list) else []
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO people (investigation_id, full_name, birth_date, city, country, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (investigation_id, name, _clean(data.get("birth_date"), 20), _clean(data.get("city"), 120),
             _clean(data.get("country"), 120), _clean(data.get("notes"), 5000)),
        )
        person_id = cur.lastrowid
        for item in identifiers[:30]:
            if not isinstance(item, dict):
                continue
            kind = _clean(item.get("kind"), 30).lower()
            value = _clean(item.get("value"), 500)
            if kind not in ("phone", "email", "username", "address", "website", "other") or not value:
                continue
            normalized = _normalize(kind, value)
            conn.execute(
                """INSERT OR IGNORE INTO person_identifiers
                   (person_id, kind, value, normalized_value, source_url, confidence)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (person_id, kind, value, normalized, _safe_url(item.get("source_url")),
                 item.get("confidence") if item.get("confidence") in ("confirmed", "probable", "unverified") else confidence),
            )
        source_url = _safe_url(data.get("source_url"))
        source_note = _clean(data.get("source_note"), 3000)
        if source_url or source_note:
            conn.execute(
                """INSERT INTO person_sources
                   (person_id, investigation_id, source_type, source_url, source_note, confidence, observed_at)
                   VALUES (?, ?, 'manual', ?, ?, ?, ?)""",
                (person_id, investigation_id, source_url, source_note, confidence,
                 _clean(data.get("observed_at"), 40) or datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
        return person_id


def update_person(person_id, data, investigation_id=None):
    data = data if isinstance(data, dict) else {}
    allowed = {"full_name": 180, "birth_date": 20, "city": 120, "country": 120, "notes": 5000}
    fields, values = [], []
    for key, limit in allowed.items():
        if key in data:
            value = _clean(data[key], limit)
            if key == "full_name" and len(value) < 2:
                raise ValueError("ФИО не может быть пустым.")
            fields.append(f"{key}=?")
            values.append(value)
    if not fields:
        return get_person(person_id, investigation_id)
    fields.append("updated_at=datetime('now')")
    values.append(int(person_id))
    sql = "UPDATE people SET " + ", ".join(fields) + " WHERE id=?"
    if investigation_id:
        sql += " AND investigation_id=?"
        values.append(investigation_id)
    with get_db() as conn:
        cur = conn.execute(sql, values)
        if not cur.rowcount:
            return None
    return get_person(person_id, investigation_id)


def add_person_relationship(person_id, data, investigation_id=None):
    related_id = int(data.get("related_person_id"))
    if int(person_id) == related_id:
        raise ValueError("Нельзя связать человека с самим собой.")
    relation = _clean(data.get("relationship_type"), 80) or "related"
    confidence = data.get("confidence") if data.get("confidence") in ("confirmed", "probable", "unverified") else "unverified"
    with get_db() as conn:
        for pid in (int(person_id), related_id):
            row = conn.execute("SELECT id FROM people WHERE id=? AND investigation_id IS ?", (pid, investigation_id)).fetchone()
            if not row:
                raise ValueError("Один из профилей не найден в текущем расследовании.")
        cur = conn.execute(
            """INSERT OR IGNORE INTO person_relationships
               (investigation_id, person_id, related_person_id, relationship_type, notes, source_url, confidence)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (investigation_id, int(person_id), related_id, relation, _clean(data.get("notes"), 2000),
             _safe_url(data.get("source_url")), confidence),
        )
        return cur.lastrowid


def delete_person(person_id, investigation_id=None):
    with get_db() as conn:
        pid = int(person_id)
        if investigation_id:
            exists = conn.execute("SELECT id FROM people WHERE id=? AND investigation_id=?", (pid, investigation_id)).fetchone()
        else:
            exists = conn.execute("SELECT id FROM people WHERE id=?", (pid,)).fetchone()
        if not exists:
            return False
        # Explicit cleanup also works when SQLite foreign-key enforcement is disabled.
        conn.execute("DELETE FROM person_identifiers WHERE person_id=?", (pid,))
        conn.execute("DELETE FROM person_sources WHERE person_id=?", (pid,))
        conn.execute("DELETE FROM person_relationships WHERE person_id=? OR related_person_id=?", (pid, pid))
        if investigation_id:
            conn.execute("DELETE FROM people WHERE id=? AND investigation_id=?", (pid, investigation_id))
        else:
            conn.execute("DELETE FROM people WHERE id=?", (pid,))
        return True
