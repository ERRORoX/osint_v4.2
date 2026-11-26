"""Regression tests for exact phone lookup in the local People Database."""
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import people_store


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


class PeoplePhoneSearchTests(unittest.TestCase):
    def test_searches_primary_identifiers_and_extra_phones_without_cases_table(self):
        with tempfile.TemporaryDirectory() as temp:
            db_path = Path(temp) / "people.sqlite3"
            with sqlite3.connect(db_path) as conn:
                conn.executescript("""
                    CREATE TABLE people (
                        id INTEGER PRIMARY KEY,
                        investigation_id TEXT,
                        full_name TEXT NOT NULL,
                        phone TEXT DEFAULT ''
                    );
                    CREATE TABLE person_identifiers (
                        id INTEGER PRIMARY KEY,
                        person_id INTEGER NOT NULL,
                        kind TEXT NOT NULL,
                        value TEXT NOT NULL,
                        normalized_value TEXT NOT NULL
                    );
                    CREATE TABLE person_extra_phones (
                        id INTEGER PRIMARY KEY,
                        person_id INTEGER NOT NULL,
                        phone TEXT NOT NULL,
                        label TEXT DEFAULT ''
                    );
                    INSERT INTO people VALUES
                        (1, 'case-a', 'Алиев А', '+992 (90) 703-9266'),
                        (2, 'case-a', 'Бобоев Б', ''),
                        (3, 'case-b', 'Каримов В', ''),
                        (4, 'case-a', 'Другая запись', '+992 90 700 0000');
                    INSERT INTO person_identifiers
                        VALUES (1, 1, 'phone', '+992907039266', '+992907039266');
                    INSERT INTO person_identifiers
                        VALUES (2, 2, 'phone', '992 90 703 9266', '992907039266');
                    INSERT INTO person_extra_phones
                        VALUES (1, 3, '+992 90-703-9266', 'additional');
                """)

            factory = lambda: temporary_connection(db_path)
            with patch.object(people_store, "get_db", factory):
                matches = people_store.find_people_by_phone(
                    "+992 90 703 9266", scope_all=True
                )
                active_matches = people_store.find_people_by_phone(
                    "992907039266", investigation_id="case-a", scope_all=False
                )

            self.assertEqual({item["id"] for item in matches}, {1, 2, 3})
            self.assertEqual({item["id"] for item in active_matches}, {1, 2})
            self.assertEqual(len(matches), 3)

    def test_does_not_require_optional_phone_tables_or_investigation_columns(self):
        with tempfile.TemporaryDirectory() as temp:
            db_path = Path(temp) / "legacy.sqlite3"
            with sqlite3.connect(db_path) as conn:
                conn.execute(
                    "CREATE TABLE people (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL)"
                )
                conn.execute("INSERT INTO people VALUES (1, 'Старый профиль')")

            factory = lambda: temporary_connection(db_path)
            with patch.object(people_store, "get_db", factory):
                matches = people_store.find_people_by_phone(
                    "+992907039266", scope_all=True
                )

            self.assertEqual(matches, [])

    def test_rejects_invalid_phone_length(self):
        with self.assertRaisesRegex(ValueError, "от 7 до 15"):
            people_store.find_people_by_phone("12345", scope_all=True)


if __name__ == "__main__":
    unittest.main()
