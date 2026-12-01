import unittest

from backend.db.people_auto_import import extract_contact_candidates, extract_structured_contact


class PeopleAutoImportTests(unittest.TestCase):
    def test_labeled_fields_without_colons(self):
        text = """ФИО Иванов Иван Иванович
Телефон +7 (999) 123-45-67
Адрес г. Москва, ул. Ленина, дом 10
"""
        items = extract_contact_candidates(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["full_name"], "Иванов Иван Иванович")
        self.assertEqual(items[0]["phone"], "+7 (999) 123-45-67")
        self.assertIn("Ленина", items[0]["address"])

    def test_unlabeled_standalone_name_and_phone(self):
        text = """Контактные данные
Петров Пётр Петрович
Связаться: +992 900 123 456
"""
        items = extract_contact_candidates(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["full_name"], "Петров Пётр Петрович")
        self.assertTrue(items[0]["phone"])

    def test_name_and_phone_on_one_line(self):
        text = "ФИО: Сидоров Алексей Сергеевич Телефон: 8 916 555-44-33"
        items = extract_contact_candidates(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["full_name"], "Сидоров Алексей Сергеевич")
        self.assertTrue(items[0]["phone"])

    def test_email_can_support_contact_without_phone(self):
        text = """ФИО: Смирнова Анна Олеговна
Email: anna@example.org
"""
        items = extract_contact_candidates(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["email"], "anna@example.org")

    def test_unlabelled_prose_is_not_promoted_to_person(self):
        text = "Иванов приехал в город, где встретил Петрова. Номер здания 12345."
        self.assertEqual(extract_contact_candidates(text), [])

    def test_structured_json_contact(self):
        item = extract_structured_contact({
            "full_name": "Тестов Тест Тестович",
            "identifiers": [{"kind": "phone", "value": "+992900123456"}],
        })
        self.assertIsNotNone(item)
        self.assertEqual(item["phone"], "+992900123456")


if __name__ == "__main__":
    unittest.main()
