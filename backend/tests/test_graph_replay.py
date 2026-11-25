"""Tests for read-only graph snapshot replay."""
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


class GraphReplayTests(unittest.TestCase):
    def test_lists_and_returns_snapshot_scoped_to_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "replay.sqlite3")
            with patch.object(graph_store, "get_db", lambda: temporary_connection(db_path)):
                investigation = graph_store.create_investigation("Replay test")
                investigation_id = investigation["id"]
                graph_store.replace_graph_data({
                    "nodes": [{"id": "domain:one", "type": "domain", "label": "one.example"}],
                    "edges": [],
                }, investigation_id)
                graph_store.replace_graph_data({
                    "nodes": [
                        {"id": "domain:one", "type": "domain", "label": "one.example"},
                        {"id": "ip:one", "type": "ip", "label": "203.0.113.1"},
                    ],
                    "edges": [{"source": "domain:one", "target": "ip:one", "label": "DNS A"}],
                }, investigation_id)

                listing = graph_store.get_graph_replay(investigation_id)
                self.assertTrue(listing["available"])
                self.assertEqual(listing["count"], 2)
                first, second = listing["snapshots"]
                self.assertEqual(first["node_count"], 1)
                self.assertEqual(second["node_count"], 2)
                self.assertEqual(second["edge_count"], 1)

                replay = graph_store.get_graph_replay(investigation_id, second["id"])
                self.assertTrue(replay["available"])
                self.assertEqual(len(replay["snapshot"]["graph"]["nodes"]), 2)
                self.assertEqual(replay["snapshot"]["id"], second["id"])

                with self.assertRaises(ValueError):
                    graph_store.get_graph_replay(investigation_id, 999999)

    def test_replay_does_not_return_snapshot_from_another_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "replay.sqlite3")
            with patch.object(graph_store, "get_db", lambda: temporary_connection(db_path)):
                first = graph_store.create_investigation("First")
                graph_store.replace_graph_data({
                    "nodes": [{"id": "domain:first", "type": "domain", "label": "first.example"}],
                    "edges": [],
                }, first["id"])
                snapshot_id = graph_store.get_graph_replay(first["id"])["snapshots"][0]["id"]
                second = graph_store.create_investigation("Second")
                with self.assertRaises(ValueError):
                    graph_store.get_graph_replay(second["id"], snapshot_id)


if __name__ == "__main__":
    unittest.main()
