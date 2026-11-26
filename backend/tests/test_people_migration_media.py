"""Tests for safe, read-only recovery of legacy PeopleDB media files."""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db.people_migration import find_legacy_person_media_file


class LegacyPeopleMediaRecoveryTests(unittest.TestCase):
    def test_resolves_exact_legacy_media_record_using_stored_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_db = root / "people.db"
            uploads = root / "uploads"
            photos = uploads / "photos"
            photos.mkdir(parents=True)
            image_path = photos / "stored-image-22.jpg"
            image_path.write_bytes(b"legacy-image-bytes")

            with sqlite3.connect(source_db) as conn:
                conn.execute("""
                    CREATE TABLE media (
                        id INTEGER PRIMARY KEY, person_id INTEGER, filename TEXT,
                        original_name TEXT, media_type TEXT, caption TEXT, created_at TEXT
                    )
                """)
                conn.execute(
                    """INSERT INTO media
                       (id, person_id, filename, original_name, media_type, caption, created_at)
                       VALUES (22, 7, ?, ?, 'photo', 'Imported photo', '2026-11-20')""",
                    ("stored-image-22.jpg", "image (2).jpg"),
                )
                # Same display name on another profile must never be selected.
                conn.execute(
                    """INSERT INTO media
                       (id, person_id, filename, original_name, media_type, caption, created_at)
                       VALUES (23, 8, ?, ?, 'photo', 'Other profile', '2026-11-20')""",
                    ("other-image.jpg", "image (2).jpg"),
                )

            with patch("db.people_migration.SOURCE_DB", source_db), patch(
                "db.people_migration.UPLOAD_DIR", uploads
            ):
                found = find_legacy_person_media_file(
                    7, "image (2).jpg", "photo", "Imported photo", "2026-11-20"
                )

            self.assertEqual(found, image_path)
            self.assertEqual(found.read_bytes(), b"legacy-image-bytes")

    def test_refuses_ambiguous_same_name_records(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_db = root / "people.db"
            uploads = root / "uploads"
            (uploads / "photos").mkdir(parents=True)
            with sqlite3.connect(source_db) as conn:
                conn.execute("""
                    CREATE TABLE media (
                        id INTEGER PRIMARY KEY, person_id INTEGER, filename TEXT,
                        original_name TEXT, media_type TEXT, caption TEXT, created_at TEXT
                    )
                """)
                conn.executemany(
                    """INSERT INTO media
                       (id, person_id, filename, original_name, media_type, caption, created_at)
                       VALUES (?, 7, ?, 'same.jpg', 'photo', '', '')""",
                    [(1, "first.jpg"), (2, "second.jpg")],
                )
            with patch("db.people_migration.SOURCE_DB", source_db), patch(
                "db.people_migration.UPLOAD_DIR", uploads
            ):
                found = find_legacy_person_media_file(7, "same.jpg", "photo")
            self.assertIsNone(found)


if __name__ == "__main__":
    unittest.main()
