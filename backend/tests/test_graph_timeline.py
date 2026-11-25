"""Regression tests for the investigation graph timeline."""
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import graph_store


@contextmanager
def temporary_connection(path):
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


class GraphTimelineTests(unittest.TestCase):
    def test_timeline_contains_first_appearance_evidence_and_graph_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "timeline.sqlite3")
            with patch.object(graph_store, "get_db", lambda: temporary_connection(db_path)):
                graph_store.replace_graph_data({
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org",
                         "provenance": {"source": "WHOIS", "tool_id": "whois",
                                        "evidence": "Domain registered", "observed_at": "2026-11-20T10:00:00+00:00"}},
                        {"id": "ip:one", "type": "ip", "label": "203.0.113.10"},
                    ],
                    "edges": [{
                        "source": "domain:root", "target": "ip:one", "label": "DNS A",
                        "provenance": {"source": "DNS resolver", "tool_id": "dnsx",
                                       "evidence": "A record observed", "confidence": 0.8,
                                       "observed_at": "2026-11-21T10:00:00+00:00"},
                    }],
                })
                graph_store.replace_graph_data({
                    "nodes": [{"id": "domain:root", "type": "domain", "label": "example.org"}],
                    "edges": [],
                })
                timeline = graph_store.get_graph_timeline()
                kinds = {item["kind"] for item in timeline["items"]}
                self.assertIn("node_added", kinds)
                self.assertIn("edge_added", kinds)
                self.assertIn("evidence", kinds)
                self.assertIn("node_removed", kinds)
                self.assertIn("edge_removed", kinds)
                removed = [item for item in timeline["items"] if item["kind"] == "edge_removed"]
                self.assertTrue(removed)
                self.assertIn("не означает опровержение", removed[0]["details"])
                evidence = [item for item in timeline["items"] if item["kind"] == "evidence"]
                self.assertTrue(any(item["source"] == "DNS resolver" and item["confidence"] == 0.8 for item in evidence))

    def test_timeline_is_investigation_scoped_and_limit_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "timeline.sqlite3")
            with patch.object(graph_store, "get_db", lambda: temporary_connection(db_path)):
                first = graph_store.create_investigation("First")
                graph_store.replace_graph_data({
                    "nodes": [{"id": "domain:first", "type": "domain", "label": "first.example"}],
                    "edges": [],
                }, first["id"])
                second = graph_store.create_investigation("Second")
                result = graph_store.get_graph_timeline(second["id"], limit=0)
                self.assertFalse(result["available"])
                self.assertEqual(result["investigation_id"], second["id"])
                self.assertEqual(result["items"], [])


if __name__ == "__main__":
    unittest.main()
