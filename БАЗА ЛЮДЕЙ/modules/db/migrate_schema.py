"""Добавляет новые колонки в уже существующую базу."""
from __future__ import annotations

from modules.db.get_connection import get_connection

NEW_COLUMNS = [
    ("people", "operator", "TEXT"),
    ("people", "country", "TEXT"),
    ("people", "birth_date", "TEXT"),
    ("people", "age", "INTEGER"),
    ("people", "city", "TEXT"),
    ("people", "address", "TEXT"),
    ("people", "is_favorite", "INTEGER DEFAULT 0"),
    ("people", "avatar", "TEXT"),
    ("people", "region", "TEXT"),
    ("people", "max", "TEXT"),
    ("people", "bank", "TEXT"),
]


def migrate_schema() -> None:
    with get_connection() as conn:
        for table, column, col_type in NEW_COLUMNS:
            cols = {
                row["name"]
                for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
            }
            if column not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS extra_phones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                phone TEXT NOT NULL,
                label TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_extra_phones_person ON extra_phones(person_id);
            CREATE INDEX IF NOT EXISTS idx_extra_phones_phone ON extra_phones(phone);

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
            CREATE INDEX IF NOT EXISTS idx_relationships_person ON person_relationships(person_id);
            CREATE INDEX IF NOT EXISTS idx_relationships_related ON person_relationships(related_person_id);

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
            CREATE INDEX IF NOT EXISTS idx_reminders_person ON reminders(person_id);
            CREATE INDEX IF NOT EXISTS idx_reminders_date ON reminders(reminder_date);

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_id INTEGER,
                old_value TEXT,
                new_value TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            );
            CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id);
            CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);

            CREATE TABLE IF NOT EXISTS search_presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                search TEXT,
                sort TEXT DEFAULT 'updated',
                tag_id INTEGER,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS idx_search_presets_tag ON search_presets(tag_id);
            """
        )
