"""Tests for the Data Center cross-table search."""
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import data_center_search


class DataCenterSearchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "search.sqlite3"
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE investigations (id TEXT PRIMARY KEY, name TEXT, created_at TEXT, updated_at TEXT);
                CREATE TABLE runs (
                    id INTEGER PRIMARY KEY, tool_id TEXT, params_json TEXT, result_json TEXT,
                    error_text TEXT, created_at TEXT, investigation_id TEXT
                );
                CREATE TABLE intelligence_findings (
                    id TEXT, investigation_id TEXT, module_id TEXT, category TEXT, title TEXT,
                    value TEXT, summary TEXT, entity_type TEXT, entity_label TEXT, source_name TEXT,
                    source_url TEXT, observed_at TEXT, created_at TEXT
                );
                CREATE TABLE data_attachments (
                    id TEXT, investigation_id TEXT, original_name TEXT, media_type TEXT,
                    size_bytes INTEGER, sha256 TEXT, source_tool TEXT, created_at TEXT
                );
                CREATE TABLE investigation_graphs (investigation_id TEXT, graph_json TEXT, updated_at TEXT);
                CREATE TABLE attachment_text_index (
                    attachment_id TEXT PRIMARY KEY, investigation_id TEXT, extracted_text TEXT,
                    extractor TEXT, status TEXT, error_text TEXT, indexed_at TEXT
                );
            """)
            conn.execute("INSERT INTO investigations VALUES ('case-1','Alice investigation','now','now')")
            conn.execute(
                "INSERT INTO runs VALUES (1,'email-search',?,?,NULL,'now','case-1')",
                (json.dumps({"query": "alice@example.org", "api_token": "hidden"}), json.dumps({"success": True, "email": "alice@example.org"})),
            )
            conn.execute(
                "INSERT INTO intelligence_findings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("finding-1", "case-1", "email-search", "email", "Alice email", "alice@example.org",
                 "Public contact", "email", "alice@example.org", "web", "https://example.org", "now", "now"),
            )
            conn.execute(
                "INSERT INTO data_attachments VALUES (?,?,?,?,?,?,?,?)",
                ("file-1", "case-1", "alice-photo.jpg", "image/jpeg", 100, "a" * 64, "photo-exif", "now"),
            )
            graph = {"nodes": [{"id": "person:1", "type": "person", "label": "Alice", "details": "Alice example"}], "edges": []}
            conn.execute("INSERT INTO investigation_graphs VALUES (?,?,?)", ("case-1", json.dumps(graph), "now"))
            conn.execute(
                "INSERT INTO attachment_text_index VALUES (?,?,?,?,?,?,?)",
                ("file-1", "case-1", "Scanned evidence mentions alice@example.org", "tesseract", "indexed", "", "now"),
            )
            conn.commit()

        @contextmanager
        def temporary_db():
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

        self.db_patch = patch.object(data_center_search, "get_db", temporary_db)
        self.db_patch.start()

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_search_finds_runs_findings_files_and_graph_nodes(self):
        result = data_center_search.search_data_center("alice")
        types = {item["type"] for item in result["results"]}
        self.assertTrue({"run", "finding", "attachment", "document_text", "investigation", "graph_node"}.issubset(types))
        self.assertGreaterEqual(result["count"], 5)

    def test_search_previews_redact_credentials(self):
        result = data_center_search.search_data_center("alice")
        run = next(item for item in result["results"] if item["type"] == "run")
        self.assertNotIn("hidden", run["params_preview"])
        self.assertIn("[REDACTED]", run["params_preview"])

    def test_short_query_is_rejected(self):
        with self.assertRaises(ValueError):
            data_center_search.search_data_center("a")


if __name__ == "__main__":
    unittest.main()
