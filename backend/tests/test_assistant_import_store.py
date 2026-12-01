"""Tests for the local ChatGPT data-package inbox."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(BACKEND_DIR))

from db import assistant_import_store


@contextmanager
def temporary_connection(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


class AssistantImportStoreTests(unittest.TestCase):
    def test_create_list_and_read_package(self):
        with tempfile.TemporaryDirectory() as directory:
            factory = lambda: temporary_connection(str(Path(directory) / "db.sqlite"))
            package = {"format": "osint-assistant-import", "version": 1,
                       "source": "ChatGPT", "title": "Test package",
                       "records": [{"category": "contact", "data": {"name": "Test User", "phone": "+10000000000"}}]}
            with patch.object(assistant_import_store, "get_db", factory):
                created = assistant_import_store.create_assistant_import(package)
                self.assertFalse(created["duplicate"])
                self.assertEqual(created["record_count"], 1)
                listed = assistant_import_store.list_assistant_imports()
                self.assertEqual(listed["count"], 1)
                full = assistant_import_store.get_assistant_import(created["id"])
                self.assertEqual(full["records"], package["records"])

    def test_duplicate_package_is_not_inserted_twice(self):
        with tempfile.TemporaryDirectory() as directory:
            factory = lambda: temporary_connection(str(Path(directory) / "db.sqlite"))
            package = {"format": "osint-assistant-import", "version": 1, "source": "ChatGPT",
                       "title": "Duplicate", "records": [{"value": "same"}]}
            with patch.object(assistant_import_store, "get_db", factory):
                first = assistant_import_store.create_assistant_import(package)
                second = assistant_import_store.create_assistant_import(package)
                self.assertEqual(first["id"], second["id"])
                self.assertTrue(second["duplicate"])
                self.assertEqual(assistant_import_store.list_assistant_imports()["count"], 1)

    def test_preserves_pdf_source_format(self):
        with tempfile.TemporaryDirectory() as directory:
            factory = lambda: temporary_connection(str(Path(directory) / "db.sqlite"))
            package = {"format": "osint-assistant-import", "version": 1,
                       "source_format": "pdf", "source": "report.pdf", "title": "PDF report",
                       "records": [{"category": "pdf_text", "page": 1, "data": {"text": "Extracted text"}}]}
            with patch.object(assistant_import_store, "get_db", factory):
                created = assistant_import_store.create_assistant_import(package)
                self.assertEqual(created["format"], "pdf")
                self.assertEqual(assistant_import_store.list_assistant_imports()["items"][0]["format"], "pdf")

    def test_rejects_credential_fields(self):
        with self.assertRaisesRegex(ValueError, "паролем"):
            assistant_import_store.create_assistant_import({
                "format": "osint-assistant-import", "version": 1, "source": "ChatGPT",
                "title": "Unsafe", "records": [{"password": "not-stored"}],
            })

    def test_rejects_wrong_format_and_empty_records(self):
        with self.assertRaisesRegex(ValueError, "Неизвестный формат"):
            assistant_import_store.create_assistant_import({"format": "other", "version": 1})
        with self.assertRaisesRegex(ValueError, "от 1 до 5000"):
            assistant_import_store.create_assistant_import({
                "format": "osint-assistant-import", "version": 1, "records": [],
            })


if __name__ == "__main__":
    unittest.main()
