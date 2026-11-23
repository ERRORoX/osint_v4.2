"""Regression tests for People Intelligence text parsing."""
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db.people_import import parse_people_text


class PeopleImportParserTests(unittest.TestCase):
    def test_parses_structured_osint_profile(self):
        raw = """DEPRESS:
📱
├ Телефон: +992 90 123 45 67
├ Оператор: Tcell
👤 Основные данные
├ ФИО: Иванов Иван Иванович
├ Дата рождения: 17.12.1997
├ Город: Душанбе
├ Email: ivan@example.com
"""
        items = parse_people_text(raw)
        self.assertEqual(len(items), 1)
        profile = items[0]
        self.assertEqual(profile["full_name"], "Иванов Иван Иванович")
        self.assertEqual(profile["birth_date"], "1997-12-17")
        self.assertEqual(profile["city"], "Душанбе")
        self.assertEqual(profile["email"], "ivan@example.com")
        self.assertTrue(profile["phone"].startswith("+992"))

    def test_merges_osint_sections_split_by_blank_lines(self):
        raw = """📱
├ Телефон: +992 90 123 45 67
├ Оператор: Tcell

👤 Основные данные
├ ФИО: Иванов Иван Иванович
├ Дата рождения: 17.12.1997
"""
        items = parse_people_text(raw)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["full_name"], "Иванов Иван Иванович")
        self.assertTrue(items[0]["phone"].startswith("+992"))

    def test_parses_multiple_contacts_separated_by_phone_lines(self):
        raw = """Имя: Иван Иванов
Телефон: +992901112233

Имя: Пётр Петров
Телефон: +992902223344
"""
        items = parse_people_text(raw)
        self.assertGreaterEqual(len(items), 2)
        self.assertTrue(any("Иван" in item["full_name"] for item in items))
        self.assertTrue(any("Пётр" in item["full_name"] for item in items))

    def test_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            parse_people_text("   ")


if __name__ == "__main__":
    unittest.main()
