"""Regression tests for People Database records shared across legacy cases."""
import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import people_import, people_store, people_tools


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


class PeopleGlobalScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "people.sqlite3"
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE people (
                    id INTEGER PRIMARY KEY,
                    investigation_id TEXT,
                    full_name TEXT NOT NULL,
                    phone TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    country TEXT DEFAULT '',
                    operator TEXT DEFAULT '',
                    age INTEGER,
                    birth_date TEXT DEFAULT '',
                    city TEXT DEFAULT '',
                    notes TEXT DEFAULT ''
                );
                CREATE TABLE person_identifiers (
                    id INTEGER PRIMARY KEY,
                    person_id INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    value TEXT NOT NULL,
                    normalized_value TEXT NOT NULL
                );
                CREATE TABLE person_records (id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL);
                CREATE TABLE person_media (id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL);
                CREATE TABLE person_relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    investigation_id TEXT,
                    person_id INTEGER NOT NULL,
                    related_person_id INTEGER NOT NULL,
                    relationship_type TEXT NOT NULL DEFAULT 'related',
                    notes TEXT DEFAULT '',
                    source_url TEXT DEFAULT '',
                    confidence TEXT NOT NULL DEFAULT 'unverified',
                    created_at TEXT DEFAULT ''
                );
                CREATE TABLE person_aliases (
                    id INTEGER PRIMARY KEY,
                    person_id INTEGER NOT NULL,
                    alias TEXT NOT NULL
                );
                CREATE TABLE person_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id INTEGER NOT NULL,
                    old_value TEXT DEFAULT '{}',
                    new_value TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT ''
                );

                INSERT INTO people
                    (id, investigation_id, full_name, phone, country, operator, age)
                VALUES
                    (1, 'legacy-case-a', 'Иванов Иван', '+992907039266', 'Таджикистан', 'Tcell', 30),
                    (2, 'legacy-case-b', 'Иванов И.', '', 'Таджикистан', 'Tcell', 31),
                    (3, 'legacy-case-b', 'Петров Пётр', '+992900000000', 'Россия', 'МегаФон', 25);

                INSERT INTO person_identifiers
                    (id, person_id, kind, value, normalized_value)
                VALUES
                    (1, 1, 'phone', '+992 90 703 9266', '+992907039266'),
                    (2, 2, 'phone', '992907039266', '+992907039266');

                INSERT INTO person_aliases (id, person_id, alias)
                VALUES (1, 1, 'shared-name'), (2, 2, 'shared-name');

                INSERT INTO person_records (id, person_id) VALUES (1, 1);
                INSERT INTO person_media (id, person_id) VALUES (1, 2);
            """)

    def tearDown(self):
        self.temp.cleanup()

    def _factory(self):
        return temporary_connection(self.db_path)

    def test_duplicate_detection_and_analytics_cover_all_legacy_cases(self):
        with patch.object(people_tools, "get_db", self._factory):
            groups = people_tools.find_people_duplicates(None)
            analytics = people_tools.get_people_analytics(None)

        phone_groups = [group for group in groups if group["kind"] == "phone"]
        self.assertEqual(len(phone_groups), 1)
        self.assertEqual({person["id"] for person in phone_groups[0]["people"]}, {1, 2})
        self.assertEqual(analytics["totals"]["people"], 3)
        self.assertEqual(analytics["totals"]["identifiers"], 2)
        self.assertEqual(analytics["totals"]["records"], 1)
        self.assertEqual(analytics["totals"]["media"], 1)

    def test_import_candidates_search_across_legacy_cases(self):
        profile = {"phones": ["+992 90 703 9266"], "email": "", "full_name": ""}
        with patch.object(people_import, "get_db", self._factory):
            candidates = people_import.find_import_candidates(profile, None)

        self.assertEqual({candidate["id"] for candidate in candidates}, {1, 2})

    def test_relationship_suggestions_and_new_links_ignore_legacy_case_ids(self):
        with patch.object(people_tools, "get_db", self._factory):
            suggestions = people_tools.suggest_people_relationships(None)
        self.assertTrue(any(
            {item["person1_id"], item["person2_id"]} == {1, 2}
            for item in suggestions
        ))

        with patch.object(people_store, "get_db", self._factory):
            relationship_id = people_store.add_person_relationship(
                1,
                {"related_person_id": 2, "relationship_type": "known", "confidence": "unverified"},
                None,
            )

        with self._factory() as conn:
            row = conn.execute(
                "SELECT * FROM person_relationships WHERE id=?", (relationship_id,)
            ).fetchone()
        self.assertIsNotNone(row)
        self.assertIsNone(row["investigation_id"])
        self.assertEqual({row["person_id"], row["related_person_id"]}, {1, 2})


if __name__ == "__main__":
    unittest.main()
