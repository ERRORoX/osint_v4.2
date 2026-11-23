"""Создаёт таблицы базы данных при первом запуске."""
from __future__ import annotations

from modules.db.ensure_dirs import ensure_dirs
from modules.db.get_connection import get_connection
from modules.db.migrate_legacy_db import migrate_legacy_db
from modules.db.migrate_schema import migrate_schema


def init_db() -> None:
    ensure_dirs()
    migrate_legacy_db()
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS people (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                phone TEXT UNIQUE,
                email TEXT,
                notes TEXT,
                operator TEXT,
                country TEXT,
                birth_date TEXT,
                age INTEGER,
                city TEXT,
                address TEXT,
                is_favorite INTEGER DEFAULT 0,
                avatar TEXT,
                region TEXT,
                max TEXT,
                bank TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                updated_at TEXT DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                text TEXT,
                record_date TEXT,
                record_time TEXT,
                category TEXT DEFAULT 'info',
                raw_text TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                media_type TEXT NOT NULL,
                filename TEXT NOT NULL,
                original_name TEXT,
                caption TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT DEFAULT '#3b82f6',
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS person_tags (
                person_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY (person_id, tag_id),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS social_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                platform TEXT NOT NULL,
                title TEXT,
                url TEXT,
                extra TEXT,
                raw TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE,
                UNIQUE(person_id, url, platform)
            );

            CREATE TABLE IF NOT EXISTS extra_phones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                phone TEXT NOT NULL,
                label TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE,
                UNIQUE(person_id, phone)
            );

            CREATE TABLE IF NOT EXISTS aliases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                alias TEXT NOT NULL,
                source TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE,
                UNIQUE(person_id, alias)
            );

            CREATE TABLE IF NOT EXISTS person_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                related_person_id INTEGER NOT NULL,
                relationship_type TEXT DEFAULT 'related',
                notes TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE,
                FOREIGN KEY (related_person_id) REFERENCES people(id) ON DELETE CASCADE,
                UNIQUE(person_id, related_person_id)
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                reminder_type TEXT DEFAULT 'custom',
                reminder_date TEXT,
                reminder_time TEXT,
                title TEXT,
                notes TEXT,
                is_completed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_id INTEGER,
                old_value TEXT,
                new_value TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );

            CREATE TABLE IF NOT EXISTS search_presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                search TEXT,
                sort TEXT DEFAULT 'updated',
                tag_id INTEGER,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE SET NULL
            );

            CREATE INDEX IF NOT EXISTS idx_records_person ON records(person_id);
            CREATE INDEX IF NOT EXISTS idx_media_person ON media(person_id);
            CREATE INDEX IF NOT EXISTS idx_people_phone ON people(phone);
            CREATE INDEX IF NOT EXISTS idx_people_name ON people(name);
            CREATE INDEX IF NOT EXISTS idx_person_tags_person ON person_tags(person_id);
            CREATE INDEX IF NOT EXISTS idx_person_tags_tag ON person_tags(tag_id);
            CREATE INDEX IF NOT EXISTS idx_social_person ON social_profiles(person_id);
            CREATE INDEX IF NOT EXISTS idx_aliases_person ON aliases(person_id);
            CREATE INDEX IF NOT EXISTS idx_extra_phones_person ON extra_phones(person_id);
            CREATE INDEX IF NOT EXISTS idx_extra_phones_phone ON extra_phones(phone);
            CREATE INDEX IF NOT EXISTS idx_relationships_person ON person_relationships(person_id);
            CREATE INDEX IF NOT EXISTS idx_relationships_related ON person_relationships(related_person_id);
            CREATE INDEX IF NOT EXISTS idx_reminders_person ON reminders(person_id);
            CREATE INDEX IF NOT EXISTS idx_reminders_date ON reminders(reminder_date);
            CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id);
            CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);
            CREATE INDEX IF NOT EXISTS idx_search_presets_tag ON search_presets(tag_id);
            """
        )
    migrate_schema()
