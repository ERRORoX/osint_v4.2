"""Unit tests for unified search query classification."""
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from unified_search import classify_query


class UnifiedSearchClassificationTests(unittest.TestCase):
    def test_email(self):
        self.assertEqual(classify_query("analyst@example.org"), "email")

    def test_international_phone(self):
        self.assertEqual(classify_query("+992 900 123 456"), "phone")

    def test_plain_phone(self):
        self.assertEqual(classify_query("900-123-456"), "phone")

    def test_username(self):
        self.assertEqual(classify_query("isroil_2026"), "username")

    def test_domain(self):
        self.assertEqual(classify_query("example.com"), "domain")

    def test_full_name(self):
        self.assertEqual(classify_query("Исроил Тагойназаров"), "name")


if __name__ == "__main__":
    unittest.main()
