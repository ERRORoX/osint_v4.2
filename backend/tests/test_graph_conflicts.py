import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from graph_conflicts import detect_finding_conflicts


class FindingConflictTests(unittest.TestCase):
    def test_detects_different_values_for_same_entity_attribute(self):
        findings = [
            {"id": "1", "entity_type": "domain", "entity_label": "example.com", "category": "registration", "title": "Registrar", "value": "Registrar A", "module_id": "whois", "source_name": "WHOIS"},
            {"id": "2", "entity_type": "domain", "entity_label": "example.com", "category": "registration", "title": "Registrar", "value": "Registrar B", "module_id": "rdap", "source_name": "RDAP"},
        ]
        result = detect_finding_conflicts(findings)
        self.assertEqual(len(result), 1)
        self.assertEqual({v["value"] for v in result[0]["values"]}, {"Registrar A", "Registrar B"})
        self.assertEqual(result[0]["source_count"], 2)
        self.assertEqual(result[0]["status"], "needs_review")

    def test_same_value_and_different_entities_are_not_conflicts(self):
        findings = [
            {"entity_type": "domain", "entity_label": "a.example", "category": "registration", "title": "Registrar", "value": "Same", "module_id": "whois"},
            {"entity_type": "domain", "entity_label": "a.example", "category": "registration", "title": "Registrar", "value": "Same", "module_id": "rdap"},
            {"entity_type": "domain", "entity_label": "b.example", "category": "registration", "title": "Registrar", "value": "Other", "module_id": "whois"},
        ]
        self.assertEqual(detect_finding_conflicts(findings), [])

    def test_ignores_records_without_entity_or_attribute(self):
        self.assertEqual(detect_finding_conflicts([
            {"category": "general", "title": "Name", "value": "A"},
            {"entity_type": "domain", "entity_label": "x.example", "category": "general", "value": "B"},
        ]), [])


if __name__ == "__main__":
    unittest.main()
