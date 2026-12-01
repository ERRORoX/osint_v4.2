"""Tests for privacy-minimised source report metadata storage."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(BACKEND_DIR))

from db import source_report_store


@contextmanager
def _temporary_connection(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


class SourceReportStoreTests(unittest.TestCase):
    def test_creates_and_lists_metadata_only_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "reports.sqlite3")
            factory = lambda: _temporary_connection(path)
            with patch.object(source_report_store, "get_db", factory):
                created = source_report_store.create_source_report({
                    "source_name": "FloeIntel",
                    "report_title": "Breach export",
                    "reported_record_count": 4,
                    "reported_dataset_count": 4,
                    "datasets": [
                        {"name": "Ok.ru", "year": "2024"},
                        {"name": "SberSpasibo", "year": "2023"},
                        {"name": "Vk Parsing", "year": "2021"},
                        {"name": "MoscowCOVID", "year": "2020"},
                    ],
                    "identifier_types": ["email", "phone", "username", "name", "location"],
                    # These fields must be ignored rather than persisted.
                    "phone": "+70000000000",
                    "passport_number": "DO_NOT_STORE",
                    "raw_records": [{"medical": "DO_NOT_STORE"}],
                })
                listed = source_report_store.list_source_reports()["items"]
                self.assertEqual(len(listed), 1)
                self.assertEqual(created["status"], "unverified")
                self.assertEqual(created["reported_record_count"], 4)
                self.assertEqual(len(created["datasets"]), 4)
                self.assertNotIn("phone", listed[0])
                self.assertNotIn("passport_number", listed[0])
                self.assertNotIn("raw_records", listed[0])
                with factory() as conn:
                    columns = {row["name"] for row in conn.execute("PRAGMA table_info(source_reports)")}
                    self.assertNotIn("phone", columns)
                    self.assertNotIn("passport_number", columns)
                    self.assertNotIn("raw_records", columns)
                    raw = " ".join(str(value) for row in conn.execute("SELECT * FROM source_reports") for value in row)
                    self.assertNotIn("+70000000000", raw)
                    self.assertNotIn("DO_NOT_STORE", raw)

    def test_rejects_unknown_identifier_types(self):
        with self.assertRaisesRegex(ValueError, "типы идентификаторов"):
            source_report_store.create_source_report({
                "source_name": "FloeIntel",
                "report_title": "Export",
                "identifier_types": ["passport_number"],
            })

    def test_rejects_invalid_dataset_year(self):
        with self.assertRaisesRegex(ValueError, "корректный год"):
            source_report_store.create_source_report({
                "source_name": "FloeIntel",
                "report_title": "Export",
                "datasets": [{"name": "Dataset", "year": "1999"}],
            })


if __name__ == "__main__":
    unittest.main()
