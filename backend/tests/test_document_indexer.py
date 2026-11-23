"""Tests for evidence text extraction and indexing."""
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import document_indexer


class DocumentIndexerTests(unittest.TestCase):
    def test_plain_text_extraction(self):
        text, extractor = document_indexer._extract_text(b"Contact alice@example.org", ".txt")
        self.assertEqual(extractor, "utf-8")
        self.assertIn("alice@example.org", text)

    def test_index_attachment_persists_extracted_text(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            file_path = root / "evidence.txt"
            file_path.write_text("Investigated domain example.org", encoding="utf-8")
            db_path = root / "index.sqlite3"

            @contextmanager
            def temporary_db():
                conn = sqlite3.connect(db_path)
                conn.row_factory = sqlite3.Row
                try:
                    yield conn
                    conn.commit()
                finally:
                    conn.close()

            fake_attachment = {
                "id": "a" * 32,
                "investigation_id": "case-1",
                "path": str(file_path),
                "original_name": "evidence.txt",
            }
            with patch.object(document_indexer, "get_attachment", return_value=fake_attachment), \
                 patch.object(document_indexer, "get_db", temporary_db):
                result = document_indexer.index_attachment("a" * 32)
            self.assertEqual(result["status"], "indexed")
            with sqlite3.connect(db_path) as conn:
                row = conn.execute("SELECT extracted_text FROM attachment_text_index").fetchone()
            self.assertIn("example.org", row[0])


if __name__ == "__main__":
    unittest.main()
