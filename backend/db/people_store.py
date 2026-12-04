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
        # Legacy PeopleDB fields and normalized child collections.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(people)")}
        additions = {
            "phone": "TEXT DEFAULT ''", "email": "TEXT DEFAULT ''",
            "operator": "TEXT DEFAULT ''", "address": "TEXT DEFAULT ''",
            "region": "TEXT DEFAULT ''", "legacy_max": "TEXT DEFAULT ''",
            "bank": "TEXT DEFAULT ''", "age": "INTEGER",
            "passport_number": "TEXT DEFAULT ''", "snils": "TEXT DEFAULT ''",
            "place_of_birth": "TEXT DEFAULT ''", "citizenship": "TEXT DEFAULT ''",
            "is_favorite": "INTEGER NOT NULL DEFAULT 0", "avatar": "TEXT DEFAULT ''",
            "legacy_id": "INTEGER",
        }
        for name, declaration in additions.items():
            if name not in columns:
                conn.execute(f'ALTER TABLE people ADD COLUMN "{name}" {declaration}')
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS person_extra_phones (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, phone TEXT NOT NULL,
            label TEXT DEFAULT '', created_at TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_person_extra_phones_person ON person_extra_phones(person_id);
        CREATE TABLE IF NOT EXISTS person_records (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, text TEXT DEFAULT '',
            record_date TEXT DEFAULT '', record_time TEXT DEFAULT '', category TEXT DEFAULT 'info',
            raw_text TEXT DEFAULT '', created_at TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_person_records_person ON person_records(person_id);
        CREATE TABLE IF NOT EXISTS person_media (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, attachment_id TEXT DEFAULT '',
            media_type TEXT DEFAULT '', original_name TEXT DEFAULT '', caption TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_person_media_person ON person_media(person_id);
        """)
        media_columns = {row["name"] for row in conn.execute("PRAGMA table_info(person_media)")}
        if "source_key" not in media_columns:
            conn.execute("ALTER TABLE person_media ADD COLUMN source_key TEXT DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_person_media_source_key ON person_media(person_id, source_key)")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_person_media_source_key_unique ON person_media(person_id, source_key) WHERE source_key <> ''")
        conn.executescript("""

        CREATE TABLE IF NOT EXISTS person_tag_catalog (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, color TEXT DEFAULT '#3b82f6', created_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS person_tags (
            person_id INTEGER NOT NULL, tag_id INTEGER NOT NULL, PRIMARY KEY(person_id, tag_id)
        );
        CREATE TABLE IF NOT EXISTS person_social_profiles (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, platform TEXT DEFAULT '',
            title TEXT DEFAULT '', url TEXT DEFAULT '', extra TEXT DEFAULT '', raw TEXT DEFAULT '',
            created_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS person_import_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            platform TEXT NOT NULL DEFAULT '',
            import_type TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'success',
            summary TEXT DEFAULT '',
            details_json TEXT DEFAULT '{}',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_person_import_history_person
            ON person_import_history(person_id, created_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS person_aliases (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, alias TEXT NOT NULL,
            source TEXT DEFAULT '', created_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS person_reminders (
            id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, reminder_type TEXT DEFAULT 'custom',
            reminder_date TEXT DEFAULT '', reminder_time TEXT DEFAULT '', title TEXT DEFAULT '',
            notes TEXT DEFAULT '', is_completed INTEGER DEFAULT 0, created_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS person_addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            address TEXT NOT NULL DEFAULT '',
            data_period TEXT DEFAULT '',
            mentions INTEGER NOT NULL DEFAULT 1,
            is_most_supported INTEGER NOT NULL DEFAULT 0,
            source_name TEXT DEFAULT '',
            source_year TEXT DEFAULT '',
            source_mentions INTEGER NOT NULL DEFAULT 0,
            source_note TEXT DEFAULT '',
            source_url TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_person_addresses_person
            ON person_addresses(person_id, id DESC);
        CREATE TABLE IF NOT EXISTS person_address_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            address_id INTEGER NOT NULL REFERENCES person_addresses(id) ON DELETE CASCADE,
            source_name TEXT DEFAULT '',
            source_year TEXT DEFAULT '',
            mentions INTEGER NOT NULL DEFAULT 0,
            source_note TEXT DEFAULT '',
            source_url TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_person_address_sources_address
            ON person_address_sources(address_id, id DESC);
        CREATE TABLE IF NOT EXISTS person_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
            source_name TEXT DEFAULT '',
            source_year TEXT DEFAULT '',
            document_type TEXT DEFAULT '',
            series_number TEXT DEFAULT '',
            issue_date TEXT DEFAULT '',
            event_date TEXT DEFAULT '',
            information_received_at TEXT DEFAULT '',
            full_name TEXT DEFAULT '',
            birth_date TEXT DEFAULT '',
            snils TEXT DEFAULT '',
            participant_role TEXT DEFAULT '',
            place_of_birth TEXT DEFAULT '',
            citizenship TEXT DEFAULT '',
            passport_number TEXT DEFAULT '',
            issuing_authority TEXT DEFAULT '',
            registered_address TEXT DEFAULT '',
            event_type TEXT DEFAULT '',
            source_url TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            confidence TEXT NOT NULL DEFAULT 'unverified',
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_person_documents_person
            ON person_documents(person_id, id DESC);
        CREATE TABLE IF NOT EXISTS person_audit_log (
            id INTEGER PRIMARY KEY, action TEXT NOT NULL, entity_type TEXT NOT NULL,
            entity_id INTEGER, old_value TEXT, new_value TEXT, created_at TEXT DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_person_audit_log_entity
            ON person_audit_log(entity_type, entity_id, created_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS person_search_presets (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, search TEXT DEFAULT '',
            sort TEXT DEFAULT 'updated', tag_id INTEGER, created_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS people_migrations (
            migration_key TEXT PRIMARY KEY, completed_at TEXT NOT NULL, stats_json TEXT NOT NULL
        );
        """)
        # Keep the schema upgrade safe if a previous panel version already
        # created the address table before the support marker was introduced.
        address_columns = {row["name"] for row in conn.execute("PRAGMA table_info(person_addresses)")}
        if "is_most_supported" not in address_columns:
            conn.execute("ALTER TABLE person_addresses ADD COLUMN is_most_supported INTEGER NOT NULL DEFAULT 0")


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


def find_people_by_phone(phone, investigation_id=None, scope_all=False, limit=100):
    """Find exact phone matches in all supported People Database phone fields.

    This query intentionally does not depend on the investigations table: the
    Phone workspace searches the permanent local People Database across scopes.
    Older databases may not yet have every optional phone table/column.
    """
    digits = re.sub(r"[^0-9]", "", str(phone or ""))
    if not 7 <= len(digits) <= 15:
        raise ValueError("Введите номер длиной от 7 до 15 цифр.")

    limit = max(1, min(100, int(limit or 100)))

    def compact(column):
        expression = f"COALESCE({column}, '')"
        for character in ("+", " ", "-", "(", ")", ".", "/"):
            expression = f"REPLACE({expression}, '{character}', '')"
        for codepoint in (9, 10, 13, 160):
            expression = f"REPLACE({expression}, char({codepoint}), '')"
        return expression

    with get_db() as conn:
        tables = {
            row["name"] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "people" not in tables:
            return []

        people_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(people)").fetchall()
        }
        if not {"id", "full_name"}.issubset(people_columns):
            raise RuntimeError("Структура таблицы людей не содержит обязательных полей.")

        has_case_column = "investigation_id" in people_columns
        if not scope_all and has_case_column and not investigation_id:
            return []
        case_select = "p.investigation_id" if has_case_column else "NULL AS investigation_id"
        primary_phone_select = "COALESCE(p.phone, '')" if "phone" in people_columns else "''"
        scope_clause = ""
        scope_params = []
        if not scope_all and has_case_column:
            scope_clause = " AND p.investigation_id=?"
            scope_params.append(investigation_id)

        matches = {}

        def collect(sql, params):
            for row in conn.execute(sql, params).fetchall():
                item = dict(row)
                matches.setdefault(int(item["id"]), item)

        if "phone" in people_columns:
            collect(
                f"""SELECT p.id, p.full_name,
                           COALESCE(p.phone, '') AS phone,
                           COALESCE(p.phone, '') AS matched_phone,
                           {case_select}
                    FROM people p
                    WHERE {compact('p.phone')}=?{scope_clause}
                    ORDER BY p.full_name COLLATE NOCASE, p.id
                    LIMIT ?""",
                [digits, *scope_params, limit],
            )

        if "person_identifiers" in tables:
            identifier_columns = {
                row["name"] for row in conn.execute(
                    "PRAGMA table_info(person_identifiers)"
                ).fetchall()
            }
            if {"person_id", "kind", "value"}.issubset(identifier_columns):
                normalized_clause = ""
                if "normalized_value" in identifier_columns:
                    normalized_clause = f" OR {compact('i.normalized_value')}=?"
                collect(
                    f"""SELECT p.id, p.full_name,
                               {primary_phone_select} AS phone,
                               i.value AS matched_phone,
                               {case_select}
                        FROM people p
                        JOIN person_identifiers i ON i.person_id=p.id
                        WHERE lower(COALESCE(i.kind, ''))='phone'
                          AND ({compact('i.value')}=?{normalized_clause}){scope_clause}
                        ORDER BY p.full_name COLLATE NOCASE, p.id
                        LIMIT ?""",
                    [digits, *([digits] if normalized_clause else []), *scope_params, limit],
                )

        if "person_extra_phones" in tables:
            extra_columns = {
                row["name"] for row in conn.execute(
                    "PRAGMA table_info(person_extra_phones)"
                ).fetchall()
            }
            if {"person_id", "phone"}.issubset(extra_columns):
                collect(
                    f"""SELECT p.id, p.full_name,
                               {primary_phone_select} AS phone,
                               ep.phone AS matched_phone,
                               {case_select}
                        FROM people p
                        JOIN person_extra_phones ep ON ep.person_id=p.id
                        WHERE {compact('ep.phone')}=?{scope_clause}
                        ORDER BY p.full_name COLLATE NOCASE, p.id
                        LIMIT ?""",
                    [digits, *scope_params, limit],
                )

    return sorted(
        matches.values(),
        key=lambda item: (str(item.get("full_name") or "").casefold(), int(item["id"])),
    )[:limit]


def list_people(investigation_id=None, query="", limit=200, sort="updated"):
    """Search people and related profile data with Unicode-aware matching.

    Related searchable values are fetched in one UNION query rather than
    issuing multiple SQL statements for every candidate profile.
    """
    unlimited = limit is None
    if not unlimited:
        limit = max(1, min(int(limit or 200), 500))
    query = _clean(query, 160)
    with get_db() as conn:
        params = []
        where = []
        if investigation_id:
            where.append("p.investigation_id = ?")
            params.append(investigation_id)
        sql = """SELECT p.*, inv.name AS investigation_name,
            (SELECT m.attachment_id FROM person_media m
             WHERE m.person_id=p.id AND COALESCE(m.attachment_id, '') <> ''
               AND (
                 lower(COALESCE(m.media_type, '')) IN ('avatar', 'photo', 'image')
                 OR lower(COALESCE(m.media_type, '')) LIKE 'image/%'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.jpg'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.jpeg'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.png'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.webp'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.gif'
                 OR lower(COALESCE(m.original_name, '')) GLOB '*.bmp'
               )
             ORDER BY CASE WHEN lower(COALESCE(m.media_type, ''))='avatar'
                                OR lower(COALESCE(m.caption, '')) LIKE '%аватар%'
                           THEN 0 ELSE 1 END,
                      m.created_at DESC, m.id DESC
             LIMIT 1) AS avatar_attachment_id,
            (SELECT COUNT(*) FROM person_identifiers i WHERE i.person_id=p.id) AS identifier_count,
            (SELECT COUNT(*) FROM person_relationships r WHERE r.person_id=p.id OR r.related_person_id=p.id) AS relationship_count,
            (SELECT COUNT(*) FROM person_records rec WHERE rec.person_id=p.id) AS record_count,
            (SELECT COUNT(*) FROM person_media med WHERE med.person_id=p.id) AS media_count
            FROM people p
            LEFT JOIN investigations inv ON inv.id = p.investigation_id"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sort = str(sort or "updated").strip().lower()
        phone_expr = """COALESCE(
            (SELECT MIN(NULLIF(i.normalized_value, ''))
             FROM person_identifiers i
             WHERE i.person_id=p.id AND i.kind='phone'),
            NULLIF(replace(replace(p.phone, ' ', ''), '-', ''), '')
        )"""
        if sort in ("phone_asc", "phone_desc"):
            direction = "ASC" if sort == "phone_asc" else "DESC"
            sql += f" ORDER BY CASE WHEN {phone_expr} IS NULL THEN 1 ELSE 0 END, {phone_expr} {direction}, p.id DESC"
        elif sort == "name_asc":
            sql += " ORDER BY lower(p.full_name) ASC, p.id DESC"
        elif sort == "name_desc":
            sql += " ORDER BY lower(p.full_name) DESC, p.id DESC"
        else:
            sql += " ORDER BY p.updated_at DESC, p.id DESC"
        rows = [dict(row) for row in conn.execute(sql, params).fetchall()]
        # Keep a phone-only index for punctuation-insensitive number searches.
        # This avoids matching a phone query against unrelated numeric notes/IDs.
        phone_values_by_person = {}
        if rows:
            person_ids = [int(row["id"]) for row in rows]
            placeholders = ",".join("?" for _ in person_ids)
            phone_rows = conn.execute(
                f"SELECT id AS person_id, phone AS value FROM people WHERE id IN ({placeholders}) AND trim(COALESCE(phone,''))<>''",
                person_ids,
            ).fetchall()
            for item in phone_rows:
                phone_values_by_person.setdefault(int(item["person_id"]), []).append(str(item["value"] or ""))
            available_tables = {item["name"] for item in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "person_identifiers" in available_tables:
                phone_rows = conn.execute(
                    f"SELECT person_id, value FROM person_identifiers WHERE lower(kind)='phone' AND person_id IN ({placeholders})",
                    person_ids,
                ).fetchall()
                for item in phone_rows:
                    phone_values_by_person.setdefault(int(item["person_id"]), []).append(str(item["value"] or ""))
            if "person_extra_phones" in available_tables:
                phone_rows = conn.execute(
                    f"SELECT person_id, phone AS value FROM person_extra_phones WHERE person_id IN ({placeholders})",
                    person_ids,
                ).fetchall()
                for item in phone_rows:
                    phone_values_by_person.setdefault(int(item["person_id"]), []).append(str(item["value"] or ""))
        if not query:
            return rows if unlimited else rows[:limit]

        normalize = lambda value: " ".join(str(value or "").casefold().replace("ё", "е").split())
        needle = normalize(query)
        tokens = [part for part in needle.split() if part]
        phone_digits_query = re.sub(r"\D", "", query)
        phone_query_valid = 7 <= len(phone_digits_query) <= 15
        if not tokens:
            return []

        # Include core profile fields and all user-entered searchable details.
        sources = [
            ("person_identifiers i", "i.person_id", "COALESCE(i.kind,'') || ' ' || COALESCE(i.value,'')"),
            ("person_extra_phones ep", "ep.person_id", "COALESCE(ep.label,'') || ' ' || COALESCE(ep.phone,'')"),
            ("person_records rec", "rec.person_id", "COALESCE(rec.text,'') || ' ' || COALESCE(rec.raw_text,'') || ' ' || COALESCE(rec.category,'')"),
            ("person_social_profiles sp", "sp.person_id", "COALESCE(sp.platform,'') || ' ' || COALESCE(sp.title,'') || ' ' || COALESCE(sp.url,'') || ' ' || COALESCE(sp.extra,'') || ' ' || COALESCE(sp.raw,'')"),
            ("person_aliases al", "al.person_id", "COALESCE(al.alias,'')"),
            ("person_sources src", "src.person_id", "COALESCE(src.source_note,'') || ' ' || COALESCE(src.source_type,'') || ' ' || COALESCE(src.source_url,'')"),
            ("person_reminders rem", "rem.person_id", "COALESCE(rem.title,'') || ' ' || COALESCE(rem.notes,'')"),
            ("person_addresses pa", "pa.person_id", "COALESCE(pa.address,'') || ' ' || COALESCE(pa.data_period,'') || ' ' || COALESCE(pa.source_name,'') || ' ' || COALESCE(pa.source_year,'') || ' ' || COALESCE(pa.source_note,'')"),
            ("person_address_sources pas", "pas.person_id", "COALESCE(pas.source_name,'') || ' ' || COALESCE(pas.source_year,'') || ' ' || COALESCE(pas.source_note,'')"),
            ("person_documents pd", "pd.person_id", "COALESCE(pd.source_name,'') || ' ' || COALESCE(pd.document_type,'') || ' ' || COALESCE(pd.series_number,'') || ' ' || COALESCE(pd.full_name,'') || ' ' || COALESCE(pd.snils,'') || ' ' || COALESCE(pd.passport_number,'') || ' ' || COALESCE(pd.issuing_authority,'') || ' ' || COALESCE(pd.registered_address,'') || ' ' || COALESCE(pd.event_type,'') || ' ' || COALESCE(pd.notes,'')"),
        ]
        union_parts = []
        union_params = []
        for table, person_expr, content_expr in sources:
            part = f"SELECT {person_expr} AS person_id, {content_expr} AS content FROM {table} JOIN people p ON p.id={person_expr}"
            if investigation_id:
                part += " WHERE p.investigation_id=?"
                union_params.append(investigation_id)
            union_parts.append(part)
        for person_expr in ("r.person_id", "r.related_person_id"):
            part = f"SELECT {person_expr} AS person_id, COALESCE(r.relationship_type,'') || ' ' || COALESCE(r.notes,'') AS content FROM person_relationships r JOIN people p ON p.id={person_expr}"
            if investigation_id:
                part += " WHERE p.investigation_id=?"
                union_params.append(investigation_id)
            union_parts.append(part)
        extra_rows = conn.execute(" UNION ALL ".join(union_parts), union_params).fetchall()
        searchable = {}
        for row in extra_rows:
            searchable.setdefault(row["person_id"], []).append(row["content"])

        matched = []
        for person in rows:
            base = " ".join(str(person.get(key) or "") for key in (
                "full_name", "city", "country", "region", "address", "phone",
                "email", "operator", "bank", "notes", "passport_number", "snils",
                "place_of_birth", "citizenship"
            ))
            haystack = normalize(base + " " + " ".join(searchable.get(person["id"], [])))
            phone_match = phone_query_valid and any(phone_digits_query in re.sub(r"\D", "", value) for value in phone_values_by_person.get(int(person["id"]), []))
            if needle in haystack or all(token in haystack for token in tokens) or phone_match:
                matched.append(person)
                if not unlimited and len(matched) >= limit:
                    break
        return matched if unlimited else matched[:limit]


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
        for key, query in {
            "records": "SELECT * FROM person_records WHERE person_id=? ORDER BY record_date DESC, record_time DESC, id DESC",
            "extra_phones": "SELECT * FROM person_extra_phones WHERE person_id=? ORDER BY id",
            "media": "SELECT m.*, a.original_name AS stored_original_name, a.media_type AS stored_media_type, a.sha256 AS sha256 FROM person_media m LEFT JOIN data_attachments a ON a.id=m.attachment_id WHERE m.person_id=? ORDER BY m.created_at DESC",
            "social_profiles": "SELECT * FROM person_social_profiles WHERE person_id=? ORDER BY platform, id",
            "aliases": "SELECT * FROM person_aliases WHERE person_id=? ORDER BY id",
            "tags": "SELECT t.* FROM person_tag_catalog t JOIN person_tags pt ON pt.tag_id=t.id WHERE pt.person_id=? ORDER BY t.name",
            "reminders": "SELECT * FROM person_reminders WHERE person_id=? ORDER BY reminder_date, reminder_time",
            "addresses": "SELECT * FROM person_addresses WHERE person_id=? ORDER BY id DESC",
            "documents": "SELECT * FROM person_documents WHERE person_id=? ORDER BY id DESC",
        }.items():
            person[key] = [dict(r) for r in conn.execute(query, (person_id,)).fetchall()]
        for address in person.get("addresses", []):
            address["sources"] = [dict(r) for r in conn.execute(
                "SELECT * FROM person_address_sources WHERE address_id=? ORDER BY id DESC",
                (address["id"],)
            ).fetchall()]
        person["sources"] = [dict(r) for r in conn.execute(
            "SELECT * FROM person_sources WHERE person_id=? ORDER BY id DESC", (person_id,)
        ).fetchall()]
        person["import_history"] = [dict(r) for r in conn.execute(
            """SELECT * FROM person_import_history
               WHERE person_id=? ORDER BY created_at DESC, id DESC LIMIT 100""",
            (person_id,)
        ).fetchall()]
        person["audit_log"] = [dict(r) for r in conn.execute(
            "SELECT * FROM person_audit_log WHERE entity_type='person' AND entity_id=? ORDER BY created_at DESC, id DESC LIMIT 200",
            (person_id,)
        ).fetchall()]
        person["relationships"] = [dict(r) for r in conn.execute(
            """SELECT r.*, p.full_name AS related_name, 'outgoing' AS direction
               FROM person_relationships r JOIN people p ON p.id=r.related_person_id
               WHERE r.person_id=? AND (? IS NULL OR r.investigation_id=?)
               UNION ALL
               SELECT r.*, p.full_name AS related_name, 'incoming' AS direction
               FROM person_relationships r JOIN people p ON p.id=r.person_id
               WHERE r.related_person_id=? AND (? IS NULL OR r.investigation_id=?)
               ORDER BY id DESC""",
            (person_id, investigation_id, investigation_id, person_id, investigation_id, investigation_id)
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
        primary_phone = _clean(data.get("phone") or next((x.get("value") for x in identifiers if isinstance(x, dict) and x.get("kind") == "phone"), ""), 80)
        primary_email = _clean(data.get("email") or next((x.get("value") for x in identifiers if isinstance(x, dict) and x.get("kind") == "email"), ""), 180)
        normalized_name = re.sub(r"[^0-9a-zа-я]+", " ", name.casefold().replace("ё", "е")).strip()
        if primary_phone:
            phone_digits = re.sub(r"\D", "", primary_phone)
            existing_phone_rows = conn.execute(
                """SELECT p.id, p.full_name, p.phone AS phone_value FROM people p
                   WHERE COALESCE(p.phone, '')<>''
                   UNION ALL
                   SELECT p.id, p.full_name, i.value FROM person_identifiers i
                   JOIN people p ON p.id=i.person_id WHERE lower(i.kind)='phone'
                   UNION ALL
                   SELECT p.id, p.full_name, ep.phone FROM person_extra_phones ep
                   JOIN people p ON p.id=ep.person_id"""
            ).fetchall()
            for existing in existing_phone_rows:
                existing_digits = re.sub(r"\D", "", str(existing["phone_value"] or ""))
                if phone_digits and phone_digits == existing_digits:
                    raise ValueError("Этот номер уже сохранён у другого профиля (ID " + str(existing["id"]) + ", " + str(existing["full_name"] or "без ФИО") + "). Один номер нельзя повторно добавлять в базу.")
        cur = conn.execute(
            """INSERT INTO people
               (investigation_id, full_name, birth_date, city, country, notes, phone, email,
                operator, address, region, legacy_max, bank, age, passport_number, snils,
                place_of_birth, citizenship, is_favorite)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (investigation_id, name, _clean(data.get("birth_date"), 20), _clean(data.get("city"), 120),
             _clean(data.get("country"), 120), _clean(data.get("notes"), 5000), primary_phone,
             primary_email, _clean(data.get("operator"), 120), _clean(data.get("address"), 500),
             _clean(data.get("region"), 120), _clean(data.get("legacy_max"), 500),
             _clean(data.get("bank"), 120), data.get("age") if str(data.get("age") or "").isdigit() else None,
             _clean(data.get("passport_number"), 120), _clean(data.get("snils"), 120),
             _clean(data.get("place_of_birth"), 180), _clean(data.get("citizenship"), 120),
             int(bool(data.get("is_favorite")))),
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
    phone_numbers = data.get("phone_numbers")
    if isinstance(phone_numbers, list):
        cleaned_phones = []
        seen_phones = set()
        for item in phone_numbers[:30]:
            value = _clean(item, 80)
            normalized = _normalize("phone", value)
            if value and normalized and normalized not in seen_phones:
                cleaned_phones.append((value, normalized))
                seen_phones.add(normalized)
        data["phone"] = cleaned_phones[0][0] if cleaned_phones else ""
    else:
        cleaned_phones = None
    allowed = {"full_name": 180, "birth_date": 20, "city": 120, "country": 120, "notes": 5000, "phone": 80, "email": 180, "operator": 120, "address": 500, "region": 120, "legacy_max": 500, "bank": 120, "passport_number": 120, "snils": 120, "place_of_birth": 180, "citizenship": 120, "avatar": 100}
    fields, values = [], []
    for key, limit in allowed.items():
        if key in data:
            value = _clean(data[key], limit)
            if key == "full_name" and len(value) < 2:
                raise ValueError("ФИО не может быть пустым.")
            fields.append(f"{key}=?")
            values.append(value)
    if "age" in data:
        try:
            fields.append("age=?")
            values.append(int(data["age"]) if str(data["age"]).strip() else None)
        except (TypeError, ValueError):
            raise ValueError("Возраст должен быть числом.")
    if "is_favorite" in data:
        fields.append("is_favorite=?")
        values.append(int(bool(data["is_favorite"])))
    if not fields:
        return get_person(person_id, investigation_id)
    fields.append("updated_at=datetime('now')")
    values.append(int(person_id))
    sql = "UPDATE people SET " + ", ".join(fields) + " WHERE id=?"
    if investigation_id:
        sql += " AND investigation_id=?"
        values.append(investigation_id)
    with get_db() as conn:
        scope = "SELECT * FROM people WHERE id=?"
        scope_params = [int(person_id)]
        if investigation_id:
            scope += " AND investigation_id=?"
            scope_params.append(investigation_id)
        before = conn.execute(scope, scope_params).fetchone()
        if not before:
            return None
        before = dict(before)
        candidate_phones = ([item[0] for item in cleaned_phones] if cleaned_phones is not None
                            else ([_clean(data.get("phone"), 80)] if "phone" in data else []))
        candidate_digits = {re.sub(r"\D", "", value) for value in candidate_phones}
        candidate_digits.discard("")
        if candidate_digits:
            phone_tables = {row["name"] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()}
            checks = [
                """SELECT p.id, p.full_name, p.phone AS phone_value FROM people p
                   WHERE p.id<>? AND COALESCE(p.phone, '')<>''"""
            ]
            if "person_identifiers" in phone_tables:
                checks.append(
                    """SELECT p.id, p.full_name, i.value FROM person_identifiers i
                       JOIN people p ON p.id=i.person_id
                       WHERE p.id<>? AND lower(i.kind)='phone'"""
                )
            if "person_extra_phones" in phone_tables:
                checks.append(
                    """SELECT p.id, p.full_name, ep.phone FROM person_extra_phones ep
                       JOIN people p ON p.id=ep.person_id WHERE p.id<>?"""
                )
            for query in checks:
                for duplicate in conn.execute(query, (int(person_id),)).fetchall():
                    duplicate_digits = re.sub(r"\D", "", str(duplicate["phone_value"] or ""))
                    if duplicate_digits in candidate_digits:
                        raise ValueError("Этот номер уже сохранён у другого профиля (ID " + str(duplicate["id"]) + ", " + str(duplicate["full_name"] or "без ФИО") + ").")
        changed_old, changed_new = {}, {}
        for key in data:
            if key not in allowed and key not in ("age", "is_favorite"):
                continue
            old_value = before.get(key)
            if key == "is_favorite":
                new_value = int(bool(data[key]))
            elif key == "age":
                new_value = int(data[key]) if str(data[key]).strip() else None
            else:
                new_value = _clean(data[key], allowed[key])
            if old_value != new_value:
                changed_old[key] = old_value
                changed_new[key] = new_value
        cur = conn.execute(sql, values)
        if not cur.rowcount:
            return None
        if cleaned_phones is not None:
            conn.execute("DELETE FROM person_identifiers WHERE person_id=? AND lower(kind)='phone'", (int(person_id),))
            conn.execute("DELETE FROM person_extra_phones WHERE person_id=?", (int(person_id),))
            for value, normalized in cleaned_phones:
                conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers
                       (person_id, kind, value, normalized_value, confidence)
                       VALUES (?, 'phone', ?, ?, 'unverified')""",
                    (int(person_id), value, normalized),
                )
        for kind, field in (("phone", "phone"), ("email", "email")):
            if field in data and _clean(data[field], 500) and cleaned_phones is None:
                value = _clean(data[field], 500)
                conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers
                       (person_id, kind, value, normalized_value, confidence)
                       VALUES (?, ?, ?, ?, 'unverified')""",
                    (int(person_id), kind, value, _normalize(kind, value)),
                )
        if changed_new:
            conn.execute(
                """INSERT INTO person_audit_log
                   (action, entity_type, entity_id, old_value, new_value, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                ("profile_updated", "person", int(person_id),
                 json.dumps(changed_old, ensure_ascii=False, default=str),
                 json.dumps(changed_new, ensure_ascii=False, default=str),
                 datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
    return get_person(person_id, investigation_id)


def add_person_relationship(person_id, data, investigation_id=None):
    related_id = int(data.get("related_person_id"))
    if int(person_id) == related_id:
        raise ValueError("Нельзя связать человека с самим собой.")
    relation = _clean(data.get("relationship_type"), 80) or "related"
    confidence = data.get("confidence") if data.get("confidence") in ("confirmed", "probable", "unverified") else "unverified"
    with get_db() as conn:
        for pid in (int(person_id), related_id):
            if investigation_id:
                row = conn.execute(
                    "SELECT id FROM people WHERE id=? AND investigation_id=?",
                    (pid, investigation_id),
                ).fetchone()
            else:
                row = conn.execute("SELECT id FROM people WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("Один из профилей не найден в базе людей.")
        cur = conn.execute(
            """INSERT OR IGNORE INTO person_relationships
               (investigation_id, person_id, related_person_id, relationship_type, notes, source_url, confidence)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (investigation_id, int(person_id), related_id, relation, _clean(data.get("notes"), 2000),
             _safe_url(data.get("source_url")), confidence),
        )
        if cur.rowcount > 0:
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            payload = {"relationship_id": cur.lastrowid, "related_person_id": related_id,
                       "relationship_type": relation, "notes": _clean(data.get("notes"), 2000)}
            encoded = json.dumps(payload, ensure_ascii=False, default=str)
            for audit_person_id in {int(person_id), related_id}:
                conn.execute(
                    """INSERT INTO person_audit_log
                       (action, entity_type, entity_id, old_value, new_value, created_at)
                       VALUES ('relationship_added', 'person', ?, '{}', ?, ?)""",
                    (audit_person_id, encoded, now),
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
        for table in ("person_extra_phones", "person_records", "person_media", "person_tags",
                      "person_social_profiles", "person_aliases", "person_reminders",
                      "person_address_sources", "person_addresses", "person_documents", "person_import_history"):
            conn.execute(f"DELETE FROM {table} WHERE person_id=?", (pid,))
        conn.execute(
            "DELETE FROM person_audit_log WHERE entity_type='person' AND entity_id=?",
            (pid,),
        )
        if investigation_id:
            conn.execute("DELETE FROM people WHERE id=? AND investigation_id=?", (pid, investigation_id))
        else:
            conn.execute("DELETE FROM people WHERE id=?", (pid,))
        return True


def upsert_imported_person(data, source_note="Автоматический импорт"):
    """Insert or enrich a person by normalized full name; never merge different names by phone."""
    data = data if isinstance(data, dict) else {}
    name = _clean(data.get("full_name"), 180)
    if len(name) < 2:
        raise ValueError("Не найдено ФИО.")
    name_key = re.sub(r"[^0-9a-zа-я]+", " ", name.casefold().replace("ё", "е")).strip()
    phone = _clean(data.get("phone"), 80)
    phone_digits = re.sub(r"\D", "", phone)
    if phone and not 7 <= len(phone_digits) <= 15:
        phone = ""
        phone_digits = ""
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        same_name = [
            row for row in conn.execute("SELECT id, full_name FROM people").fetchall()
            if re.sub(r"[^0-9a-zа-я]+", " ", str(row["full_name"] or "").casefold().replace("ё", "е")).strip() == name_key
        ]
        phone_owner = None
        if phone_digits:
            phone_rows = conn.execute(
                """SELECT p.id, p.full_name, p.phone AS value FROM people p WHERE COALESCE(p.phone,'')<>''
                   UNION ALL SELECT p.id, p.full_name, i.value FROM person_identifiers i JOIN people p ON p.id=i.person_id WHERE lower(i.kind)='phone'
                   UNION ALL SELECT p.id, p.full_name, ep.phone FROM person_extra_phones ep JOIN people p ON p.id=ep.person_id"""
            ).fetchall()
            for row in phone_rows:
                if re.sub(r"\D", "", str(row["value"] or "")) == phone_digits:
                    phone_owner = row
                    break
        matched_ids = {int(row["id"]) for row in same_name}
        if phone_owner and int(phone_owner["id"]) not in matched_ids:
            raise ValueError("Конфликт: номер уже привязан к другому ФИО (профиль ID " + str(phone_owner["id"]) + "). Запись не объединена.")
        if same_name:
            same_name_ids = {int(row["id"]) for row in same_name}
            person_id = int(phone_owner["id"]) if phone_owner and int(phone_owner["id"]) in same_name_ids else int(same_name[0]["id"])
            existing = conn.execute("SELECT * FROM people WHERE id=?", (person_id,)).fetchone()
            updates = {}
            for key in ("phone", "email", "address", "birth_date", "city", "country", "region", "citizenship"):
                incoming = _clean(data.get(key), 500)
                if incoming and not _clean(existing[key] if key in existing.keys() else ""):
                    updates[key] = incoming
            if updates:
                assignments = ", ".join(f"{key}=?" for key in updates)
                conn.execute(f"UPDATE people SET {assignments}, updated_at=datetime('now') WHERE id=?",
                             [*updates.values(), person_id])
        else:
            cur = conn.execute(
                """INSERT INTO people (full_name, birth_date, city, country, notes, phone, email, address, region, citizenship)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (name, _clean(data.get("birth_date"),20), _clean(data.get("city"),120),
                 _clean(data.get("country"),120), _clean(data.get("notes"),4500), phone,
                 _clean(data.get("email"),180), _clean(data.get("address"),500),
                 _clean(data.get("region"),120), _clean(data.get("citizenship"),120))
            )
            person_id = int(cur.lastrowid)
        for kind, value in (("phone", phone), ("email", _clean(data.get("email"),180))):
            if value:
                conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers (person_id, kind, value, normalized_value, confidence)
                       VALUES (?, ?, ?, ?, 'unverified')""",
                    (person_id, kind, value, _normalize(kind, value))
                )
        note = _clean(source_note, 3000)
        if note and not conn.execute(
            "SELECT 1 FROM person_sources WHERE person_id=? AND source_type='document_import' AND source_note=?",
            (person_id, note)
        ).fetchone():
            conn.execute(
                """INSERT INTO person_sources (person_id, source_type, source_note, confidence, observed_at)
                   VALUES (?, 'document_import', ?, 'unverified', datetime('now'))""", (person_id, note)
            )
        return {"person_id": person_id, "created": not bool(same_name), "merged": bool(same_name), "full_name": name}
