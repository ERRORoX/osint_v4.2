"""Regression tests for the single canonical SQLite database path."""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import database


def _make_db(path, people=0):
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE people (id INTEGER PRIMARY KEY, full_name TEXT)")
        conn.executemany(
            "INSERT INTO people (full_name) VALUES (?)",
            [(f"Person {index}",) for index in range(people)],
        )


def _people_count(path):
    with sqlite3.connect(path) as conn:
        return conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]


class DatabasePathResolutionTests(unittest.TestCase):
    def test_migrates_legacy_backend_database_when_canonical_file_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "backend").mkdir()
            legacy = root / "backend" / "osint_panel.db"
            canonical = root / "data" / "osint_panel.db"
            _make_db(legacy, people=2)
            with patch.object(database, "BASE_DIR", str(root)):
                self.assertEqual(database._resolve_db_path(), str(canonical))
            self.assertTrue(canonical.is_file())
            self.assertEqual(_people_count(canonical), 2)
            # Migration is a copy: legacy source remains intact.
            self.assertTrue(legacy.is_file())
            self.assertEqual(_people_count(legacy), 2)

    def test_existing_canonical_database_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            (root / "backend").mkdir()
            canonical = root / "data" / "osint_panel.db"
            legacy = root / "backend" / "osint_panel.db"
            _make_db(canonical, people=0)
            _make_db(legacy, people=2)
            with patch.object(database, "BASE_DIR", str(root)):
                self.assertEqual(database._resolve_db_path(), str(canonical))
            self.assertEqual(_people_count(canonical), 0)
            self.assertEqual(_people_count(legacy), 2)

    def test_uses_canonical_path_when_no_database_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(database, "BASE_DIR", str(root)):
                self.assertEqual(
                    database._resolve_db_path(),
                    str(root / "data" / "osint_panel.db"),
                )
            self.assertTrue((root / "data").is_dir())

    def test_environment_override_cannot_split_application_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            custom = root / "custom.sqlite"
            with patch.object(database, "BASE_DIR", str(root)), patch.dict(
                os.environ, {"OSINT_DB_PATH": str(custom)}
            ):
                self.assertEqual(
                    database._resolve_db_path(),
                    str(root / "data" / "osint_panel.db"),
                )
            self.assertFalse(custom.exists())


    def test_connections_use_busy_timeout_and_wal_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = str(Path(directory) / "panel.sqlite")
            with patch.object(database, "DB_PATH", database_path):
                database.init_db()
                with database.get_db() as conn:
                    busy_timeout = conn.execute("PRAGMA busy_timeout").fetchone()[0]
                    journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
                self.assertEqual(busy_timeout, 30000)
                self.assertEqual(str(journal_mode).lower(), "wal")


if __name__ == "__main__":
    unittest.main()
