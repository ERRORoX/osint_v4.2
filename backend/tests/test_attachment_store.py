"""Tests for local Data Center attachment storage."""
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import sys
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import attachment_store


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


class AttachmentStoreTests(unittest.TestCase):
    def test_save_list_download_metadata_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "data.sqlite3"
            storage = root / "evidence_files"
            factory = lambda: _temporary_connection(db_path)
            png = bytes.fromhex("89504e470d0a1a0a") + b"test-image"

            with patch.object(attachment_store, "get_db", factory), \
                 patch.object(attachment_store, "STORAGE_DIR", storage):
                saved = attachment_store.save_attachment_bytes(
                    png, "../../original.png", source_tool="unit-test"
                )
                self.assertEqual(saved["original_name"], "original.png")
                self.assertEqual(saved["size_bytes"], len(png))
                self.assertEqual(len(saved["sha256"]), 64)

                items = attachment_store.list_attachments()["items"]
                self.assertEqual(len(items), 1)
                self.assertEqual(items[0]["id"], saved["id"])

                loaded = attachment_store.get_attachment(saved["id"])
                self.assertTrue(Path(loaded["path"]).is_file())
                self.assertEqual(Path(loaded["path"]).read_bytes(), png)

                self.assertTrue(attachment_store.delete_attachment(saved["id"])["deleted"])
                self.assertFalse(storage.joinpath(saved["id"] + ".png").exists())
                self.assertEqual(attachment_store.list_attachments()["count"], 0)

    def test_identical_files_are_deduplicated_per_investigation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "data.sqlite3"
            storage = root / "files"
            factory = lambda: _temporary_connection(db_path)
            with sqlite3.connect(db_path) as connection:
                connection.execute("CREATE TABLE investigations (id TEXT PRIMARY KEY)")
                connection.execute("INSERT INTO investigations (id) VALUES ('case-a')")
                connection.commit()
            png = bytes.fromhex("89504e470d0a1a0a") + b"same-image"
            with patch.object(attachment_store, "get_db", factory), \
                 patch.object(attachment_store, "STORAGE_DIR", storage):
                first = attachment_store.save_attachment_bytes(png, "first.png", "case-a")
                second = attachment_store.save_attachment_bytes(png, "second.png", "case-a")
                self.assertEqual(first["id"], second["id"])
                self.assertEqual(attachment_store.list_attachments("case-a")["count"], 1)

    def test_rejects_extension_and_content_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "data.sqlite3"
            factory = lambda: _temporary_connection(db_path)
            with patch.object(attachment_store, "get_db", factory), \
                 patch.object(attachment_store, "STORAGE_DIR", Path(directory) / "files"):
                with self.assertRaisesRegex(ValueError, "не соответствует"):
                    attachment_store.save_attachment_bytes(b"not-a-png", "bad.png")
                with self.assertRaisesRegex(ValueError, "не поддерживается"):
                    attachment_store.save_attachment_bytes(b"plain text", "secret.bin")

    def test_case_cleanup_removes_attached_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "data.sqlite3"
            storage = root / "files"
            factory = lambda: _temporary_connection(db_path)
            with sqlite3.connect(db_path) as connection:
                connection.execute("CREATE TABLE investigations (id TEXT PRIMARY KEY)")
                connection.execute("INSERT INTO investigations (id) VALUES ('case-a')")
                connection.commit()
            png = bytes.fromhex("89504e470d0a1a0a") + b"test-image"
            with patch.object(attachment_store, "get_db", factory), \
                 patch.object(attachment_store, "STORAGE_DIR", storage):
                saved = attachment_store.save_attachment_bytes(png, "photo.png", "case-a")
                self.assertEqual(attachment_store.delete_attachments_for_investigation("case-a"), 1)
                self.assertEqual(attachment_store.list_attachments()["count"], 0)
                self.assertFalse(storage.joinpath(saved["id"] + ".png").exists())

    def test_reads_legacy_evidence_directory_without_moving_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "data.sqlite3"
            current_storage = root / "uploads"
            legacy_storage = root / "old_evidence"
            legacy_storage.mkdir()
            stored_name = "a" * 32 + ".jpg"
            original = bytes.fromhex("ffd8ff") + b"legacy-photo"
            (legacy_storage / stored_name).write_bytes(original)
            factory = lambda: _temporary_connection(db_path)

            with (
                patch.object(attachment_store, "get_db", factory),
                patch.object(attachment_store, "STORAGE_DIR", current_storage),
                patch.object(attachment_store, "LEGACY_STORAGE_DIRS", (legacy_storage,)),
            ):
                with factory() as conn:
                    attachment_store._ensure(conn)
                    conn.execute(
                        """INSERT INTO data_attachments
                           (id, investigation_id, original_name, stored_name, media_type,
                            size_bytes, sha256, source_tool, created_at)
                           VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?)""",
                        ("a" * 32, "legacy.jpg", stored_name, "image/jpeg",
                         len(original), "b" * 64, "legacy-test", "2026-01-01T00:00:00+00:00"),
                    )

                loaded = attachment_store.get_attachment("a" * 32)
                self.assertEqual(Path(loaded["path"]), legacy_storage / stored_name)
                self.assertEqual((legacy_storage / stored_name).read_bytes(), original)
                self.assertFalse(current_storage.exists())

    def test_investigation_scope_is_enforced_on_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db_path = root / "data.sqlite3"
            storage = root / "files"
            factory = lambda: _temporary_connection(db_path)
            with sqlite3.connect(db_path) as connection:
                connection.execute("CREATE TABLE investigations (id TEXT PRIMARY KEY)")
                connection.execute("INSERT INTO investigations (id) VALUES ('case-a')")
                connection.commit()
            png = bytes.fromhex("89504e470d0a1a0a") + b"test-image"
            with patch.object(attachment_store, "get_db", factory), \
                 patch.object(attachment_store, "STORAGE_DIR", storage):
                saved = attachment_store.save_attachment_bytes(png, "photo.png", "case-a")
                with self.assertRaisesRegex(ValueError, "текущем расследовании"):
                    attachment_store.delete_attachment(saved["id"], "case-b")
                self.assertTrue(Path(attachment_store.get_attachment(saved["id"])["path"]).is_file())


if __name__ == "__main__":
    unittest.main()
