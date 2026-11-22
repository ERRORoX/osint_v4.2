"""Tests for the investigation-scoped Intelligence Center findings store."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(BACKEND_DIR))

from db import graph_store, intelligence_store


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


class IntelligenceStoreTests(unittest.TestCase):
    def test_findings_are_deduplicated_and_investigation_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "intel.sqlite3")
            factory = lambda: _temporary_connection(path)
            with patch.object(graph_store, "get_db", factory), patch.object(intelligence_store, "get_db", factory):
                first = graph_store.list_investigations()["active_id"]
                second = graph_store.create_investigation("Второе дело")["id"]
                payload = {
                    "module_id": "domain-search", "category": "dns",
                    "title": "A-запись", "value": "example.org",
                    "entity_type": "domain", "source_name": "DNS",
                    "source_url": "https://example.org/dns",
                    "confidence": 0.9, "metadata": {"record": "A"},
                }
                saved = intelligence_store.save_finding(payload, first)
                duplicate = intelligence_store.save_finding(payload, first)
                other_case = intelligence_store.save_finding(payload, second)
                self.assertEqual(saved["id"], duplicate["id"])
                self.assertNotEqual(saved["id"], other_case["id"])
                self.assertEqual(intelligence_store.list_findings(first)["count"], 1)
                self.assertEqual(intelligence_store.list_findings(second)["count"], 1)
                self.assertEqual(intelligence_store.list_findings(first, module_id="domain-search")["items"][0]["metadata"], {"record": "A"})

    def test_rejects_invalid_source_url_and_confidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "intel.sqlite3")
            factory = lambda: _temporary_connection(path)
            with patch.object(graph_store, "get_db", factory), patch.object(intelligence_store, "get_db", factory):
                active = graph_store.list_investigations()["active_id"]
                base = {"module_id": "email-intelligence", "title": "Проверка", "value": "test@example.org"}
                with self.assertRaisesRegex(ValueError, "HTTP"):
                    intelligence_store.save_finding({**base, "source_url": "javascript:alert(1)"}, active)
                with self.assertRaisesRegex(ValueError, "confidence"):
                    intelligence_store.save_finding({**base, "confidence": 2}, active)

    def test_deleting_investigation_cleans_up_its_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "intel.sqlite3")
            factory = lambda: _temporary_connection(path)
            with patch.object(graph_store, "get_db", factory), patch.object(intelligence_store, "get_db", factory):
                first = graph_store.list_investigations()["active_id"]
                second = graph_store.create_investigation("Второе дело")["id"]
                intelligence_store.save_finding({
                    "module_id": "domain-search", "title": "Первое", "value": "first.example",
                }, first)
                intelligence_store.save_finding({
                    "module_id": "domain-search", "title": "Второе", "value": "second.example",
                }, second)
                graph_store.delete_investigation(first)
                self.assertEqual(intelligence_store.list_findings(second)["count"], 1)
                with self.assertRaisesRegex(ValueError, "Расследование не найдено"):
                    intelligence_store.list_findings(first)

    def test_delete_cannot_cross_investigation_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "intel.sqlite3")
            factory = lambda: _temporary_connection(path)
            with patch.object(graph_store, "get_db", factory), patch.object(intelligence_store, "get_db", factory):
                first = graph_store.list_investigations()["active_id"]
                second = graph_store.create_investigation("Второе дело")["id"]
                item = intelligence_store.save_finding({
                    "module_id": "person-intelligence", "title": "Публичная страница",
                    "value": "https://example.org/profile",
                }, first)
                with self.assertRaisesRegex(ValueError, "текущем расследовании"):
                    intelligence_store.delete_finding(item["id"], second)
                self.assertEqual(intelligence_store.list_findings(first)["count"], 1)
                intelligence_store.delete_finding(item["id"], first)
                self.assertEqual(intelligence_store.list_findings(first)["count"], 0)


if __name__ == "__main__":
    unittest.main()
