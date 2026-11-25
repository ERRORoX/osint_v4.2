"""Regression tests for safe SQLite database path discovery."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import database


class DatabasePathResolutionTests(unittest.TestCase):
    def test_uses_backend_database_when_data_database_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "backend").mkdir()
            (root / "backend" / "osint_panel.db").write_bytes(b"existing-db")
            with patch.object(database, "BASE_DIR", str(root)), patch.dict(os.environ, {}, clear=False):
                os.environ.pop("OSINT_DB_PATH", None)
                self.assertEqual(database._resolve_db_path(), str(root / "backend" / "osint_panel.db"))

    def test_uses_backend_database_when_data_file_is_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            (root / "backend").mkdir()
            (root / "data" / "osint_panel.db").touch()
            (root / "backend" / "osint_panel.db").write_bytes(b"existing-db")
            with patch.object(database, "BASE_DIR", str(root)), patch.dict(os.environ, {}, clear=False):
                os.environ.pop("OSINT_DB_PATH", None)
                self.assertEqual(database._resolve_db_path(), str(root / "backend" / "osint_panel.db"))

    def test_prefers_populated_canonical_data_database(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            (root / "backend").mkdir()
            (root / "data" / "osint_panel.db").write_bytes(b"canonical-db")
            (root / "backend" / "osint_panel.db").write_bytes(b"legacy-db")
            with patch.object(database, "BASE_DIR", str(root)), patch.dict(os.environ, {}, clear=False):
                os.environ.pop("OSINT_DB_PATH", None)
                self.assertEqual(database._resolve_db_path(), str(root / "data" / "osint_panel.db"))

    def test_explicit_environment_path_has_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            custom = root / "custom.sqlite"
            with patch.object(database, "BASE_DIR", str(root)), patch.dict(os.environ, {"OSINT_DB_PATH": str(custom)}):
                self.assertEqual(database._resolve_db_path(), str(custom))


if __name__ == "__main__":
    unittest.main()
