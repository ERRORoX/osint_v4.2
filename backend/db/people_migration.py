"""One-time, non-destructive migration from the legacy PeopleDB SQLite file."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from .database import BASE_DIR, DB_PATH, get_db
from .attachment_store import save_attachment_bytes
from .storage_paths import BACKUPS_DIR
from .graph_store import list_investigations, create_investigation, activate_investigation

SOURCE_DIR = Path(BASE_DIR) / "БАЗА ЛЮДЕЙ"
SOURCE_DB = SOURCE_DIR / "data" / "people.db"
UPLOAD_DIR = SOURCE_DIR / "data" / "uploads"
MIGRATION_KEY = "people-db-v1"


def _rows(conn, table):
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    if not exists:
        return []
    return [dict(row) for row in conn.execute(f'SELECT * FROM "{table}"').fetchall()]


def _file_for(media_type, filename):
    name = Path(str(filename or "").replace("\\", "/")).name
    if not name:
        return None
    folders = {
        "photo": ("photos", "avatars"),
        "avatar": ("avatars",),
        "voice": ("voice",),
        "video": ("video",),
    }.get(str(media_type or "").lower(), ("photos", "avatars", "voice", "video"))
    for folder in folders:
        candidate = UPLOAD_DIR / folder / name
        if candidate.is_file():
            return candidate
    # Older releases sometimes stored files directly in uploads/.
    candidate = UPLOAD_DIR / name
    return candidate if candidate.is_file() else None


def find_legacy_person_media_file(legacy_person_id, original_name, media_type="", caption="", created_at=""):
    """Resolve one exact legacy media record to its original file without modifying data."""
    if not legacy_person_id or not original_name or not SOURCE_DB.is_file():
        return None
    try:
        uri = "file:" + quote(str(SOURCE_DB.resolve())) + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as source:
            source.row_factory = sqlite3.Row
            table = source.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='media'"
            ).fetchone()
            if not table:
                return None
            rows = source.execute(
                "SELECT * FROM media WHERE person_id = ?", (legacy_person_id,)
            ).fetchall()
    except (sqlite3.Error, OSError, ValueError):
        return None

    wanted = Path(str(original_name).replace("\\", "/")).name.casefold()
    candidates = []
    for row in rows:
        item = dict(row)
        names = {
            Path(str(item.get("filename") or "").replace("\\", "/")).name.casefold(),
            Path(str(item.get("original_name") or "").replace("\\", "/")).name.casefold(),
        }
        names.discard("")
        if wanted in names:
            candidates.append(item)

    # Narrow duplicate filenames only with exact metadata; never guess between files.
    for key, expected in (("media_type", media_type), ("caption", caption), ("created_at", created_at)):
        if len(candidates) <= 1 or not expected:
            continue
        exact = [item for item in candidates if str(item.get(key) or "") == str(expected)]
        if exact:
            candidates = exact
    if len(candidates) != 1:
        return None

    item = candidates[0]
    return _file_for(item.get("media_type") or media_type,
                     item.get("filename") or item.get("original_name") or original_name)


def inspect_legacy_person_media_source(legacy_person_id, original_name):
    """Return non-sensitive diagnostics for legacy media recovery."""
    result = {
        "source_database_exists": SOURCE_DB.is_file(),
        "legacy_person_linked": bool(legacy_person_id),
        "media_table_exists": False,
        "media_records_for_person": 0,
        "matching_filename_records": 0,
        "legacy_upload_directory_exists": UPLOAD_DIR.is_dir(),
        "candidate_file_found": False,
    }
    if not result["source_database_exists"] or not legacy_person_id:
        return result
    try:
        uri = "file:" + quote(str(SOURCE_DB.resolve())) + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as source:
            result["media_table_exists"] = bool(source.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='media'"
            ).fetchone())
            if not result["media_table_exists"]:
                return result
            source.row_factory = sqlite3.Row
            rows = source.execute(
                "SELECT * FROM media WHERE person_id = ?", (legacy_person_id,)
            ).fetchall()
        result["media_records_for_person"] = len(rows)
        wanted = Path(str(original_name or "").replace("\\\\", "/")).name.casefold()
        matching = []
        for row in rows:
            item = dict(row)
            names = {
                Path(str(item.get("filename") or "").replace("\\\\", "/")).name.casefold(),
                Path(str(item.get("original_name") or "").replace("\\\\", "/")).name.casefold(),
            }
            names.discard("")
            if wanted and wanted in names:
                matching.append(item)
        result["matching_filename_records"] = len(matching)
        if len(matching) == 1:
            item = matching[0]
            result["candidate_file_found"] = bool(_file_for(
                item.get("media_type"), item.get("filename") or item.get("original_name")
            ))
    except (sqlite3.Error, OSError, ValueError):
        result["source_database_readable"] = False
    return result


def migrate_legacy_people_db():
    """Import all legacy PeopleDB records into the active OSINT investigation.

    The source database and upload directory are read-only and never removed.
    A full backup of the central DB is created before any changes.
    """
    if not SOURCE_DB.is_file():
        return {"status": "source-not-found", "source": str(SOURCE_DB)}
    with get_db() as conn:
        done = conn.execute(
            "SELECT stats_json FROM people_migrations WHERE migration_key=?",
            (MIGRATION_KEY,),
        ).fetchone()
    if done:
        stats = json.loads(done["stats_json"])
        # The People Database UI is scoped to the active investigation.
        # Restore the case that owns the imported rows before reporting
        # the migration as complete, so a page reload cannot hide them.
        imported_case_id = stats.get("investigation_id")
        if imported_case_id:
            try:
                activate_investigation(imported_case_id)
            except ValueError:
                # Keep the imported rows intact if the case was removed.
                pass
        return {"status": "already-migrated", "stats": stats}

    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    backup_dir = BACKUPS_DIR
    backup_dir.mkdir(parents=True, exist_ok=True)
    if Path(DB_PATH).is_file():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"osint_panel_before_people_migration_{stamp}.db"
        source_conn = sqlite3.connect(DB_PATH)
        backup_conn = sqlite3.connect(backup_path)
        try:
            source_conn.backup(backup_conn)
        finally:
            backup_conn.close()
            source_conn.close()

    source_uri = "file:" + quote(SOURCE_DB.as_posix(), safe="/:") + "?mode=ro"
    source = sqlite3.connect(source_uri, uri=True)
    source.row_factory = sqlite3.Row
    try:
        integrity = source.execute("PRAGMA quick_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Исходная база PeopleDB не прошла quick_check: {integrity}")
        people = _rows(source, "people")
        records = _rows(source, "records")
        media = _rows(source, "media")
        tags = _rows(source, "tags")
        person_tags = _rows(source, "person_tags")
        socials = _rows(source, "social_profiles")
        extra_phones = _rows(source, "extra_phones")
        aliases = _rows(source, "aliases")
        relationships = _rows(source, "person_relationships")
        reminders = _rows(source, "reminders")
        audit = _rows(source, "audit_log")
        presets = _rows(source, "search_presets")
    finally:
        source.close()

    investigations = list_investigations()
    investigation_id = investigations.get("active_id")
    if not investigation_id:
        case = create_investigation("Импорт PeopleDB")
        investigation_id = case["id"]

    # Copy binary files first. Existing Data Center files are reused by SHA-256.
    attachment_by_legacy_media = {}
    attachment_by_avatar = {}
    missing_media = 0
    for item in media:
        path = _file_for(item.get("media_type"), item.get("filename"))
        if not path:
            missing_media += 1
            continue
        try:
            saved = save_attachment_bytes(
                path.read_bytes(), item.get("original_name") or path.name,
                investigation_id=investigation_id,
                source_tool="people-database-migration", allow_large=True,
            )
            attachment_by_legacy_media[item["id"]] = saved["id"]
        except Exception:
            missing_media += 1

    for person in people:
        avatar = person.get("avatar")
        if not avatar:
            continue
        path = _file_for("avatar", avatar)
        if not path:
            continue
        try:
            saved = save_attachment_bytes(
                path.read_bytes(), path.name,
                investigation_id=investigation_id,
                source_tool="people-database-avatar-migration", allow_large=True,
            )
            attachment_by_avatar[person["id"]] = saved["id"]
        except Exception:
            pass

    stats = {
        "people": len(people), "records": len(records), "media": len(media),
        "media_copied": len(attachment_by_legacy_media),
        "media_missing": missing_media, "avatars_copied": len(attachment_by_avatar),
        "tags": len(tags), "social_profiles": len(socials),
        "extra_phones": len(extra_phones), "aliases": len(aliases),
        "relationships": len(relationships), "reminders": len(reminders),
        "audit_log": len(audit), "search_presets": len(presets),
        "investigation_id": investigation_id,
    }

    with get_db() as conn:
        # A second check protects against concurrent application starts.
        if conn.execute(
            "SELECT 1 FROM people_migrations WHERE migration_key=?", (MIGRATION_KEY,)
        ).fetchone():
            return {"status": "already-migrated", "stats": stats}

        person_map = {}
        for p in people:
            cur = conn.execute(
                """INSERT INTO people
                   (investigation_id, full_name, birth_date, city, country, notes,
                    created_at, updated_at, phone, email, operator, address, region,
                    legacy_max, bank, age, is_favorite, avatar, legacy_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    investigation_id, p.get("name") or "Без имени",
                    p.get("birth_date") or "", p.get("city") or "",
                    p.get("country") or "", p.get("notes") or "",
                    p.get("created_at") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    p.get("updated_at") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    p.get("phone") or "", p.get("email") or "", p.get("operator") or "",
                    p.get("address") or "", p.get("region") or "", p.get("max") or "",
                    p.get("bank") or "", p.get("age"), int(p.get("is_favorite") or 0),
                    p.get("avatar") or "", p.get("id"),
                ),
            )
            new_id = cur.lastrowid
            person_map[p["id"]] = new_id
            for kind, value in (("phone", p.get("phone")), ("email", p.get("email"))):
                if value:
                    normalized = str(value).strip().casefold() if kind == "email" else "".join(ch for ch in str(value) if ch.isdigit() or ch == "+")
                    conn.execute(
                        """INSERT OR IGNORE INTO person_identifiers
                           (person_id, kind, value, normalized_value, confidence)
                           VALUES (?, ?, ?, ?, 'unverified')""",
                        (new_id, kind, str(value), normalized),
                    )

        for item in extra_phones:
            pid = person_map.get(item.get("person_id"))
            if not pid:
                continue
            value = str(item.get("phone") or "").strip()
            if value:
                normalized = "".join(ch for ch in value if ch.isdigit() or ch == "+")
                conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers
                       (person_id, kind, value, normalized_value, confidence)
                       VALUES (?, 'phone', ?, ?, 'unverified')""", (pid, value, normalized)
                )
                conn.execute(
                    "INSERT INTO person_extra_phones (person_id, phone, label, created_at) VALUES (?, ?, ?, ?)",
                    (pid, value, item.get("label") or "", item.get("created_at") or ""),
                )

        for item in records:
            pid = person_map.get(item.get("person_id"))
            if pid:
                conn.execute(
                    """INSERT INTO person_records
                       (person_id, text, record_date, record_time, category, raw_text, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (pid, item.get("text") or "", item.get("record_date") or "",
                     item.get("record_time") or "", item.get("category") or "info",
                     item.get("raw_text") or "", item.get("created_at") or ""),
                )

        for item in media:
            pid = person_map.get(item.get("person_id"))
            if pid:
                conn.execute(
                    """INSERT INTO person_media
                       (person_id, attachment_id, media_type, original_name, caption, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (pid, attachment_by_legacy_media.get(item.get("id"), ""),
                     item.get("media_type") or "", item.get("original_name") or item.get("filename") or "",
                     item.get("caption") or "", item.get("created_at") or ""),
                )

        for person in people:
            pid = person_map.get(person.get("id"))
            attachment_id = attachment_by_avatar.get(person.get("id"))
            if pid and attachment_id:
                conn.execute(
                    """INSERT INTO person_media
                       (person_id, attachment_id, media_type, original_name, caption, created_at)
                       VALUES (?, ?, 'avatar', ?, 'Аватар профиля', ?)""",
                    (pid, attachment_id, person.get("avatar") or "", person.get("created_at") or ""),
                )

        tag_map = {}
        for item in tags:
            cur = conn.execute(
                "INSERT INTO person_tag_catalog (name, color, created_at) VALUES (?, ?, ?)",
                (item.get("name") or "Тег", item.get("color") or "#3b82f6", item.get("created_at") or ""),
            )
            tag_map[item.get("id")] = cur.lastrowid
        for item in person_tags:
            pid = person_map.get(item.get("person_id"))
            mapped_tag_id = tag_map.get(item.get("tag_id"))
            if pid and mapped_tag_id:
                conn.execute(
                    "INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)",
                    (pid, mapped_tag_id),
                )

        for item in socials:
            pid = person_map.get(item.get("person_id"))
            if pid:
                conn.execute(
                    """INSERT INTO person_social_profiles
                       (person_id, platform, title, url, extra, raw, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (pid, item.get("platform") or "", item.get("title") or "",
                     item.get("url") or "", item.get("extra") or "", item.get("raw") or "",
                     item.get("created_at") or ""),
                )
                if item.get("url"):
                    value = str(item["url"])
                    conn.execute(
                        """INSERT OR IGNORE INTO person_identifiers
                           (person_id, kind, value, normalized_value, confidence)
                           VALUES (?, 'website', ?, ?, 'unverified')""", (pid, value, value.casefold())
                    )

        for item in aliases:
            pid = person_map.get(item.get("person_id"))
            if pid:
                conn.execute(
                    "INSERT INTO person_aliases (person_id, alias, source, created_at) VALUES (?, ?, ?, ?)",
                    (pid, item.get("alias") or "", item.get("source") or "", item.get("created_at") or ""),
                )
                if item.get("alias"):
                    value = str(item["alias"])
                    conn.execute(
                        """INSERT OR IGNORE INTO person_identifiers
                           (person_id, kind, value, normalized_value, confidence)
                           VALUES (?, 'username', ?, ?, 'unverified')""", (pid, value, value.casefold())
                    )

        for item in relationships:
            a, b = person_map.get(item.get("person_id")), person_map.get(item.get("related_person_id"))
            if a and b and a != b:
                conn.execute(
                    """INSERT OR IGNORE INTO person_relationships
                       (investigation_id, person_id, related_person_id, relationship_type, notes, confidence)
                       VALUES (?, ?, ?, ?, ?, 'unverified')""",
                    (investigation_id, a, b, item.get("relationship_type") or "related", item.get("notes") or ""),
                )

        for item in reminders:
            pid = person_map.get(item.get("person_id"))
            if pid:
                conn.execute(
                    """INSERT INTO person_reminders
                       (person_id, reminder_type, reminder_date, reminder_time, title, notes, is_completed, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pid, item.get("reminder_type") or "custom",
                     item.get("reminder_date") or "", item.get("reminder_time") or "",
                     item.get("title") or "", item.get("notes") or "",
                     int(item.get("is_completed") or 0), item.get("created_at") or ""),
                )

        for item in audit:
            entity_type = item.get("entity_type") or "person"
            old_entity_id = item.get("entity_id")
            mapped_entity_id = person_map.get(old_entity_id, old_entity_id) if entity_type == "person" else old_entity_id
            conn.execute(
                """INSERT INTO person_audit_log
                   (action, entity_type, entity_id, old_value, new_value, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (item.get("action") or "import", entity_type, mapped_entity_id,
                 item.get("old_value"), item.get("new_value"), item.get("created_at") or ""),
            )
        for item in presets:
            conn.execute(
                """INSERT INTO person_search_presets
                   (name, search, sort, tag_id, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (item.get("name") or "Поиск", item.get("search") or "",
                 item.get("sort") or "updated", tag_map.get(item.get("tag_id")), item.get("created_at") or ""),
            )

        conn.execute(
            "INSERT INTO people_migrations (migration_key, completed_at, stats_json) VALUES (?, ?, ?)",
            (MIGRATION_KEY, datetime.now(timezone.utc).isoformat(timespec="seconds"),
             json.dumps(stats, ensure_ascii=False)),
        )
    return {"status": "migrated", "stats": stats, "backup_dir": str(backup_dir)}
