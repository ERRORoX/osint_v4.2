"""Tests for converting SpiderFoot events into relationship graph data."""
import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from spiderfoot_graph import build_spiderfoot_graph_payload


class SpiderFootGraphImportTests(unittest.TestCase):
    def test_imports_supported_entities_and_links_to_scan_target_with_caveat(self):
        graph = build_spiderfoot_graph_payload(
            "example.com",
            [
                {"type": "IP_ADDRESS", "data": "203.0.113.8", "module": "sfp_dnsresolve"},
                {"type": "EMAILADDR", "data": "admin@example.com", "module": "sfp_email"},
                {"type": "RAW_DATA", "data": "ignored", "module": "sfp_unknown"},
            ],
            scan_id="scan-1",
            observed_at="2026-11-25T10:00:00Z",
        )
        self.assertEqual(len(graph["nodes"]), 3)
        self.assertEqual(len(graph["edges"]), 2)
        self.assertIn("scan-1", graph["nodes"][0]["provenance"]["evidence"])
        self.assertTrue(all(edge["label"] == "Обнаружено при сканировании" for edge in graph["edges"]))
        self.assertTrue(all(edge["provenance"]["confidence"] == 0.3 for edge in graph["edges"]))
        self.assertIn("прямая связь с целью не утверждается", graph["edges"][0]["provenance"]["evidence"])

    def test_uses_spiderfoot_source_field_when_it_matches_an_imported_entity(self):
        graph = build_spiderfoot_graph_payload(
            "example.com",
            [
                {"type": "DOMAIN_NAME", "data": "sub.example.com", "source": "example.com", "module": "sfp_dns"},
                {"type": "IP_ADDRESS", "data": "203.0.113.8", "source": "sub.example.com", "module": "sfp_dnsresolve"},
            ],
        )
        self.assertEqual(len(graph["nodes"]), 3)
        edges = {(edge["source"], edge["target"]): edge for edge in graph["edges"]}
        subdomain = next(node for node in graph["nodes"] if node["label"] == "sub.example.com")
        ip = next(node for node in graph["nodes"] if node["label"] == "203.0.113.8")
        self.assertIn((subdomain["id"], ip["id"]), edges)
        self.assertEqual(edges[(subdomain["id"], ip["id"])]["label"], "IP-адрес")
        self.assertEqual(edges[(subdomain["id"], ip["id"])]["provenance"]["confidence"], 0.55)

    def test_deduplicates_repeated_events_and_is_stable_across_scans(self):
        events = [
            {"type": "IP_ADDRESS", "data": "203.0.113.8", "module": "sfp_dns"},
            {"type": "IP_ADDRESS", "data": "203.0.113.8", "module": "sfp_dns"},
        ]
        first = build_spiderfoot_graph_payload("example.com", events, scan_id="a")
        second = build_spiderfoot_graph_payload("example.com", events, scan_id="b")
        self.assertEqual([node["id"] for node in first["nodes"]], [node["id"] for node in second["nodes"]])
        self.assertIn("Сканирование: a", first["nodes"][1]["provenance"]["evidence"])
        self.assertIn("Сканирование: b", second["nodes"][1]["provenance"]["evidence"])
        self.assertEqual(len(first["nodes"]), 2)
        self.assertEqual(len(first["edges"]), 1)

    def test_rejects_malformed_values_and_does_not_invent_edges_without_source_or_target(self):
        graph = build_spiderfoot_graph_payload(
            "not-a-domain",
            [
                {"type": "IP_ADDRESS", "data": "not-an-ip", "module": "sfp"},
                {"type": "EMAILADDR", "data": "not-an-email", "module": "sfp"},
                {"type": "HUMAN_NAME", "data": "Example Person", "module": "sfp"},
            ],
        )
        self.assertEqual(len(graph["nodes"]), 1)
        self.assertEqual(graph["nodes"][0]["type"], "person")
        self.assertEqual(graph["edges"], [])


if __name__ == "__main__":
    unittest.main()
