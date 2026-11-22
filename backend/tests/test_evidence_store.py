"""Tests for evidence persistence and investigation scoping."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(BACKEND_DIR))

from db import evidence_store, graph_store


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


class EvidenceStoreTests(unittest.TestCase):
    def test_evidence_is_isolated_by_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "evidence.sqlite3")
            connection_factory = lambda: _temporary_connection(db_path)
            with patch.object(evidence_store, "get_db", connection_factory), patch.object(graph_store, "get_db", connection_factory):
                first = graph_store.create_investigation("Первое расследование")
                second = graph_store.create_investigation("Второе расследование")

                evidence_store.create_evidence({
                    "title": "Публичная страница 1",
                    "url": "https://example.org/one",
                    "investigation_id": first["id"],
                })
                evidence_store.create_evidence({
                    "title": "Публичная страница 2",
                    "url": "https://example.net/two",
                    "investigation_id": second["id"],
                })

                first_items = evidence_store.list_evidence(first["id"])["items"]
                second_items = evidence_store.list_evidence(second["id"])["items"]
                self.assertEqual([item["title"] for item in first_items], ["Публичная страница 1"])
                self.assertEqual([item["title"] for item in second_items], ["Публичная страница 2"])
                self.assertEqual(evidence_store.list_evidence()["count"], 2)

    def test_rejects_non_http_source_urls(self):
        with self.assertRaises(ValueError):
            evidence_store.create_evidence({
                "title": "Недопустимый источник",
                "url": "file:///etc/passwd",
            })

    def test_rejects_invalid_sha256(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            evidence_store.create_evidence({
                "title": "Материал",
                "url": "https://example.org/report",
                "sha256": "not-a-valid-hash",
            })

    def test_rejects_unknown_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "evidence.sqlite3")
            factory = lambda: _temporary_connection(db_path)
            with patch.object(evidence_store, "get_db", factory), patch.object(graph_store, "get_db", factory):
                graph_store.list_investigations()  # Create the investigations schema before validating the foreign ID.
                with self.assertRaisesRegex(ValueError, "Расследование не найдено"):
                    evidence_store.create_evidence({
                        "title": "Материал",
                        "url": "https://example.org/report",
                        "investigation_id": "missing-investigation",
                    })

    def test_update_and_delete_evidence_are_scoped_to_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "evidence.sqlite3")
            factory = lambda: _temporary_connection(db_path)
            with patch.object(evidence_store, "get_db", factory), patch.object(graph_store, "get_db", factory):
                first = graph_store.create_investigation("Первое расследование")
                second = graph_store.create_investigation("Второе расследование")
                item = evidence_store.create_evidence({
                    "title": "Материал первого дела",
                    "url": "https://example.org/first",
                    "investigation_id": first["id"],
                })

                with self.assertRaisesRegex(ValueError, "текущем расследовании"):
                    evidence_store.update_evidence(item["id"], {"notes": "Чужая заметка"}, second["id"])
                unchanged = evidence_store.list_evidence(first["id"])["items"][0]
                self.assertEqual(unchanged["notes"], "")

                with self.assertRaisesRegex(ValueError, "текущем расследовании"):
                    evidence_store.delete_evidence(item["id"], second["id"])
                self.assertEqual(evidence_store.list_evidence(first["id"])["count"], 1)

                updated = evidence_store.update_evidence(item["id"], {"notes": "Своя заметка"}, first["id"])
                self.assertEqual(updated["notes"], "Своя заметка")
                self.assertEqual(evidence_store.delete_evidence(item["id"], first["id"])["deleted"], True)
                self.assertEqual(evidence_store.list_evidence(first["id"])["count"], 0)

    def test_update_and_delete_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "evidence.sqlite3")
            with patch.object(evidence_store, "get_db", lambda: _temporary_connection(db_path)):
                item = evidence_store.create_evidence({
                    "title": "Публичный отчёт",
                    "url": "https://example.org/report",
                })
                updated = evidence_store.update_evidence(item["id"], {"notes": "Проверено вручную"})
                self.assertEqual(updated["notes"], "Проверено вручную")
                self.assertEqual(evidence_store.delete_evidence(item["id"]), {
                    "deleted": True, "id": item["id"]
                })
                with self.assertRaisesRegex(ValueError, "Материал не найден"):
                    evidence_store.delete_evidence(item["id"])


if __name__ == "__main__":
    unittest.main()
