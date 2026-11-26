"""Tests for safe, read-only recovery of legacy PeopleDB media files."""
import sqlite3
import zipfile
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db.people_migration import (
    find_legacy_person_media_file,
    find_unique_person_media_file,
    find_person_media_backup_file,
)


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


    def test_finds_unique_media_in_nested_legacy_upload_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "archive" / "photos" / "2025"
            nested.mkdir(parents=True)
            image_path = nested / "image (2).jpg"
            image_path.write_bytes(b"nested-legacy-image")
            with patch("db.people_migration._person_media_storage_roots", return_value=[root]):
                found = find_unique_person_media_file("image (2).jpg", "photo")
            self.assertEqual(found, image_path)
            self.assertEqual(found.read_bytes(), b"nested-legacy-image")

    def test_refuses_duplicate_filenames_in_known_storage_roots(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = root / "first" / "photos"
            second = root / "second" / "photos"
            first.mkdir(parents=True)
            second.mkdir(parents=True)
            (first / "duplicate.jpg").write_bytes(b"first")
            (second / "duplicate.jpg").write_bytes(b"second")
            with patch(
                "db.people_migration._person_media_storage_roots",
                return_value=[root / "first", root / "second"],
            ):
                found = find_unique_person_media_file("duplicate.jpg", "photo")
            self.assertIsNone(found)

    def test_recovers_attachment_from_full_backup_by_legacy_profile_link(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            backups = root / "backups"
            backups.mkdir()
            db_file = root / "backup.sqlite3"
            attachment_id = "a" * 32
            stored_name = attachment_id + ".jpg"
            image_bytes = bytes.fromhex("ffd8ff") + b"backup-photo"
            with sqlite3.connect(db_file) as conn:
                conn.executescript("""
                    CREATE TABLE people (id INTEGER PRIMARY KEY, legacy_id INTEGER);
                    CREATE TABLE person_media (
                        id INTEGER PRIMARY KEY, person_id INTEGER, attachment_id TEXT,
                        media_type TEXT, original_name TEXT, caption TEXT, created_at TEXT
                    );
                    CREATE TABLE data_attachments (
                        id TEXT PRIMARY KEY, stored_name TEXT, original_name TEXT,
                        source_tool TEXT
                    );
                """)
                conn.execute("INSERT INTO people (id, legacy_id) VALUES (7, 42)")
                conn.execute(
                    """INSERT INTO person_media
                       (id, person_id, attachment_id, media_type, original_name, caption, created_at)
                       VALUES (22, 7, ?, 'photo', 'image (2).jpg', 'Imported photo', '2026-11-20')""",
                    (attachment_id,),
                )
                conn.execute(
                    """INSERT INTO data_attachments
                       (id, stored_name, original_name, source_tool)
                       VALUES (?, ?, 'image (2).jpg', 'people-database-migration')""",
                    (attachment_id, stored_name),
                )
            backup_path = backups / "osint_panel_full_backup_test.zip"
            with zipfile.ZipFile(backup_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.write(db_file, "database/osint_panel.db")
                archive.writestr("uploads/" + stored_name, image_bytes)

            with patch("db.people_migration.BACKUPS_DIR", backups):
                recovered = find_person_media_backup_file(
                    42, "image (2).jpg", "photo", "Imported photo", "2026-11-20"
                )

            self.assertIsNotNone(recovered)
            self.assertEqual(recovered[0], image_bytes)
            self.assertEqual(recovered[1], stored_name)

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
