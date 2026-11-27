"""Tests for the persistent relationship graph SQLite store."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(BACKEND_DIR))

from db import graph_store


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


class RelationshipGraphStoreTests(unittest.TestCase):
    def test_merge_is_persistent_and_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                first = graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org"},
                        {"id": "ip:one", "type": "ip", "label": "203.0.113.10"},
                    ],
                    "edges": [{"source": "domain:root", "target": "ip:one", "label": "DNS A"}],
                })
                self.assertEqual(len(first["nodes"]), 2)
                self.assertEqual(len(first["edges"]), 1)

                second_payload = {
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org"},
                        {"id": "email:one", "type": "email", "label": "admin@example.org"},
                    ],
                    "edges": [{"source": "domain:root", "target": "email:one", "label": "email найден"}],
                }
                merged = graph_store.merge_graph_data(second_payload)
                repeated = graph_store.merge_graph_data(second_payload)
                loaded = graph_store.get_graph_data()

                self.assertEqual(len(merged["nodes"]), 3)
                self.assertEqual(len(merged["edges"]), 2)
                self.assertEqual(len(repeated["nodes"]), 3)
                self.assertEqual(len(repeated["edges"]), 2)
                self.assertEqual(len(loaded["nodes"]), 3)
                self.assertEqual(len(loaded["edges"]), 2)
                self.assertIsNotNone(loaded["updated_at"])

                # Position updates merge into the existing graph instead of replacing it.
                moved = graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org", "x": 333, "y": 222},
                    ],
                    "edges": [],
                })
                moved_root = next(node for node in moved["nodes"] if node["id"] == "domain:root")
                self.assertEqual(moved_root["x"], 333)
                self.assertEqual(moved_root["y"], 222)
                self.assertEqual(len(moved["nodes"]), 3)

    def test_www_subdomain_is_distinct_from_parent_domain(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "imei.tj"},
                        {"id": "domain:www", "type": "domain", "label": "www.imei.tj"},
                        {"id": "domain:api", "type": "domain", "label": "api.imei.tj"},
                        {"id": "domain:wwwapi", "type": "domain", "label": "www.api.imei.tj"},
                    ],
                    "edges": [
                        {"source": "domain:root", "target": "domain:www", "label": "поддомен"},
                        {"source": "domain:root", "target": "domain:api", "label": "поддомен"},
                        {"source": "domain:root", "target": "domain:wwwapi", "label": "поддомен"},
                    ],
                })
                labels = {node["label"] for node in saved["nodes"]}
                self.assertEqual(labels, {"imei.tj", "www.imei.tj", "api.imei.tj", "www.api.imei.tj"})
                self.assertEqual(len(saved["nodes"]), 4)
                self.assertEqual(len(saved["edges"]), 3)

                repeated = graph_store.merge_graph_data({
                    "nodes": [{"id": "domain:www", "type": "domain", "label": "www.imei.tj"}],
                    "edges": [],
                })
                self.assertEqual(len(repeated["nodes"]), 4)

    def test_edge_provenance_accumulates_across_merges(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                base_nodes = [
                    {"id": "domain:root", "type": "domain", "label": "example.org"},
                    {"id": "ip:one", "type": "ip", "label": "203.0.113.10"},
                ]
                graph_store.merge_graph_data({
                    "nodes": base_nodes,
                    "edges": [{
                        "source": "domain:root", "target": "ip:one", "label": "DNS A",
                        "provenance": {"source": "DNS resolver", "tool_id": "dnsx",
                                       "evidence": "example.org [A] 203.0.113.10"},
                    }],
                })
                merged = graph_store.merge_graph_data({
                    "nodes": base_nodes,
                    "edges": [{
                        "source": "domain:root", "target": "ip:one", "label": "DNS A",
                        "provenance": {"source": "Passive DNS", "tool_id": "passive-dns",
                                       "evidence": "Historical A record"},
                    }],
                })
                provenance = merged["edges"][0]["provenance"]
                self.assertEqual(provenance["source"], "DNS resolver | Passive DNS")
                self.assertEqual(provenance["tool_id"], "dnsx | passive-dns")
                self.assertIn("example.org [A]", provenance["evidence"])
                self.assertIn("Historical A record", provenance["evidence"])

    def test_edge_evidence_history_tracks_new_observations_and_confidence(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                nodes = [
                    {"id": "domain:root", "type": "domain", "label": "example.org"},
                    {"id": "ip:one", "type": "ip", "label": "203.0.113.10"},
                ]
                first = graph_store.merge_graph_data({
                    "nodes": nodes,
                    "edges": [{
                        "source": "domain:root", "target": "ip:one", "label": "DNS A",
                        "provenance": {
                            "source": "DNS resolver", "tool_id": "dnsx",
                            "evidence": "A record observed", "confidence": 0.7,
                            "observed_at": "2026-11-21T10:00:00+00:00",
                        },
                    }],
                })
                initial_history = first["edges"][0]["provenance"]["history"]
                self.assertEqual(len(initial_history), 1)
                self.assertEqual(initial_history[0]["confidence"], 0.7)

                updated = graph_store.merge_graph_data({
                    "nodes": nodes,
                    "edges": [{
                        "source": "domain:root", "target": "ip:one", "label": "DNS A",
                        "provenance": {
                            "source": "Passive DNS", "tool_id": "passive-dns",
                            "evidence": "Historical record corroborates current result",
                            "confidence": 0.95,
                            "observed_at": "2026-11-22T10:00:00+00:00",
                        },
                    }],
                })
                history = updated["edges"][0]["provenance"]["history"]
                self.assertEqual(len(history), 2)
                self.assertEqual(history[0]["tool_id"], "dnsx")
                self.assertEqual(history[1]["tool_id"], "passive-dns")
                self.assertEqual(history[1]["confidence"], 0.95)
                self.assertEqual(updated["edges"][0]["provenance"]["confidence"], 0.95)

    def test_graph_snapshots_compare_added_removed_and_changed_items(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                first = {
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org"},
                        {"id": "ip:old", "type": "ip", "label": "203.0.113.10"},
                    ],
                    "edges": [{
                        "source": "domain:root", "target": "ip:old", "label": "DNS A",
                        "provenance": {"source": "DNS", "tool_id": "dnsx", "evidence": "old A record", "confidence": 0.7},
                    }],
                }
                graph_store.replace_graph_data(first)
                unavailable = graph_store.get_graph_changes()
                self.assertFalse(unavailable["available"])

                second = {
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "example.org"},
                        {"id": "ip:new", "type": "ip", "label": "203.0.113.20"},
                    ],
                    "edges": [{
                        "source": "domain:root", "target": "ip:new", "label": "DNS A",
                        "provenance": {"source": "Passive DNS", "tool_id": "passive-dns", "evidence": "new A record", "confidence": 0.95},
                    }],
                }
                graph_store.replace_graph_data(second)
                changes = graph_store.get_graph_changes()
                self.assertTrue(changes["available"])
                self.assertEqual(changes["summary"]["added_nodes"], 1)
                self.assertEqual(changes["summary"]["removed_nodes"], 1)
                self.assertEqual(changes["summary"]["added_edges"], 1)
                self.assertEqual(changes["summary"]["removed_edges"], 1)

    def test_graph_changes_include_runs_linked_to_investigation_between_snapshots(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                with sqlite3.connect(db_path) as connection:
                    connection.row_factory = sqlite3.Row
                    connection.execute("""
                        CREATE TABLE runs (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            tool_id TEXT NOT NULL,
                            params_json TEXT NOT NULL,
                            result_json TEXT,
                            error_text TEXT,
                            created_at TEXT DEFAULT (datetime('now')),
                            investigation_id TEXT
                        )
                    """)
                    connection.commit()

                graph_store.replace_graph_data({
                    "nodes": [{"id": "domain:root", "type": "domain", "label": "example.org"}],
                    "edges": [],
                })
                first = graph_store.get_graph_data()
                with sqlite3.connect(db_path) as connection:
                    first_snapshot_id = connection.execute(
                        "SELECT id FROM graph_snapshots WHERE investigation_id = ? ORDER BY id DESC LIMIT 1",
                        (first["investigation_id"],),
                    ).fetchone()[0]
                    connection.execute(
                        """INSERT INTO runs (tool_id, params_json, result_json, error_text, created_at, investigation_id)
                           VALUES (?, ?, ?, NULL, ?, ?)""",
                        (
                            "theharvester", "{}",
                            '{"success":true,"stats":{"duration_ms":1250,"unique_urls":12,"unique_hosts":4}}',
                            "2026-11-21 12:00:00",
                            first["investigation_id"],
                        ),
                    )
                    connection.commit()
                graph_store.merge_graph_data({
                    "nodes": [{"id": "ip:one", "type": "ip", "label": "203.0.113.10"}],
                    "edges": [],
                })
                with sqlite3.connect(db_path) as connection:
                    second_snapshot_id = connection.execute(
                        "SELECT id FROM graph_snapshots WHERE investigation_id = ? ORDER BY id DESC LIMIT 1",
                        (first["investigation_id"],),
                    ).fetchone()[0]
                    connection.execute(
                        "UPDATE graph_snapshots SET captured_at = ? WHERE id = ?",
                        ("2026-11-20T12:00:00+00:00", first_snapshot_id),
                    )
                    connection.execute(
                        "UPDATE graph_snapshots SET captured_at = ? WHERE id = ?",
                        ("2026-11-22T12:00:00+00:00", second_snapshot_id),
                    )
                    connection.commit()
                changes = graph_store.get_graph_changes()
                self.assertTrue(changes["available"])
                self.assertEqual(len(changes["operations"]), 1)
                self.assertEqual(changes["operations"][0]["tool_id"], "theharvester")
                self.assertEqual(changes["operations"][0]["status"], "success")
                self.assertEqual(changes["operations"][0]["unique_urls"], 12)

    def test_graph_snapshots_ignore_layout_only_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                graph = {"nodes": [{"id": "domain:root", "type": "domain", "label": "example.org", "x": 10, "y": 20}], "edges": []}
                graph_store.replace_graph_data(graph)
                moved = {"nodes": [{"id": "domain:root", "type": "domain", "label": "example.org", "x": 300, "y": 400}], "edges": []}
                graph_store.replace_graph_data(moved)
                changes = graph_store.get_graph_changes()
                self.assertFalse(changes["available"])
                self.assertEqual(len(changes["snapshots"]), 1)

    def test_preserves_wide_graph_coordinates(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.replace_graph_data({
                    "nodes": [
                        {"id": "domain:root", "type": "domain", "label": "root.example", "x": 1200, "y": 400},
                        {"id": "ip:far", "type": "ip", "label": "203.0.113.20", "x": 2450, "y": 900},
                    ],
                    "edges": [{"source": "domain:root", "target": "ip:far", "label": "DNS"}],
                })
                positions = {node["id"]: (node["x"], node["y"]) for node in saved["nodes"]}
                self.assertEqual(positions["domain:root"], (1200, 400))
                self.assertEqual(positions["ip:far"], (2450, 900))
                loaded = graph_store.get_graph_data()
                loaded_positions = {node["id"]: (node["x"], node["y"]) for node in loaded["nodes"]}
                self.assertEqual(loaded_positions, positions)

    def test_recovers_legacy_graph_when_investigation_record_exists_without_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                with sqlite3.connect(db_path) as connection:
                    connection.row_factory = sqlite3.Row
                    connection.execute("""
                        CREATE TABLE relationship_graph (
                            id INTEGER PRIMARY KEY CHECK (id = 1),
                            graph_json TEXT NOT NULL,
                            updated_at TEXT NOT NULL
                        )
                    """)
                    connection.execute(
                        "INSERT INTO relationship_graph (id, graph_json, updated_at) VALUES (1, ?, ?)",
                        ('{"nodes":[{"id":"domain:legacy","type":"domain","label":"legacy.example"}],"edges":[]}', "2026-11-20T00:00:00+00:00"),
                    )
                    connection.execute("""
                        CREATE TABLE investigations (
                            id TEXT PRIMARY KEY, name TEXT NOT NULL,
                            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                        )
                    """)
                    connection.execute(
                        "INSERT INTO investigations (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
                        ("existing-investigation", "Старое расследование", "2026-11-19", "2026-11-19"),
                    )
                    connection.commit()
                graph = graph_store.get_graph_data()
                self.assertEqual([node["id"] for node in graph["nodes"]], ["domain:legacy"])
                self.assertEqual(graph["investigation_id"], "existing-investigation")

    def test_named_investigations_keep_graphs_isolated(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                first = graph_store.list_investigations()
                self.assertEqual(len(first["items"]), 1)
                first_id = first["active_id"]
                graph_store.merge_graph_data({
                    "nodes": [{"id": "domain:first", "type": "domain", "label": "first.example"}],
                    "edges": [],
                })
                second = graph_store.create_investigation("Второе расследование")
                second_id = second["id"]
                self.assertNotEqual(first_id, second_id)
                self.assertEqual(graph_store.get_graph_data()["nodes"], [])
                graph_store.merge_graph_data({
                    "nodes": [{"id": "domain:second", "type": "domain", "label": "second.example"}],
                    "edges": [],
                })
                graph_store.activate_investigation(first_id)
                first_graph = graph_store.get_graph_data()
                self.assertEqual([node["id"] for node in first_graph["nodes"]], ["domain:first"])
                graph_store.rename_investigation(first_id, "Переименованное расследование")
                names = {item["id"]: item["name"] for item in graph_store.list_investigations()["items"]}
                self.assertEqual(names[first_id], "Переименованное расследование")
                graph_store.delete_investigation(second_id)
                remaining = graph_store.list_investigations()
                self.assertEqual(len(remaining["items"]), 1)
                self.assertEqual(remaining["active_id"], first_id)

    def test_preserves_valid_provenance_and_rejects_unsafe_source_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                # Add both endpoints before creating a relationship.
                saved = graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:evidence", "type": "domain", "label": "evidence.example",
                         "provenance": {"source": "Passive DNS", "tool_id": "dnsx",
                                        "source_url": "https://example.org/report",
                                        "observed_at": "2026-11-21T10:00:00Z",
                                        "confidence": 0.875, "evidence": "A record observed"}},
                        {"id": "ip:evidence", "type": "ip", "label": "203.0.113.8"},
                    ],
                    "edges": [{"source": "domain:evidence", "target": "ip:evidence", "label": "DNS A",
                               "provenance": {"source": "DNS response", "source_url": "javascript:alert(1)", "confidence": 5}}],
                })
                node = next(item for item in saved["nodes"] if item["id"] == "domain:evidence")
                edge = saved["edges"][0]
                self.assertEqual(node["provenance"]["source"], "Passive DNS")
                self.assertEqual(node["provenance"]["source_url"], "https://example.org/report")
                self.assertEqual(node["provenance"]["confidence"], 0.875)
                self.assertNotIn("source_url", edge["provenance"])
                self.assertNotIn("confidence", edge["provenance"])
                self.assertEqual(graph_store.get_graph_data()["nodes"][0]["provenance"]["tool_id"], "dnsx")

    def test_investigation_notes_are_persistent_and_isolated(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                first = graph_store.list_investigations()["active_id"]
                note = graph_store.create_investigation_note("Проверить DNS-историю", first)
                self.assertEqual(note["content"], "Проверить DNS-историю")
                self.assertEqual(graph_store.list_investigation_notes(first)["items"][0]["id"], note["id"])
                second = graph_store.create_investigation("Второе дело")["id"]
                self.assertEqual(graph_store.list_investigation_notes(second)["items"], [])
                self.assertEqual(len(graph_store.list_investigation_notes(first)["items"]), 1)
                graph_store.delete_investigation_note(note["id"], first)
                self.assertEqual(graph_store.list_investigation_notes(first)["items"], [])
                with self.assertRaises(ValueError):
                    graph_store.create_investigation_note("   ", first)
                with self.assertRaises(ValueError):
                    graph_store.create_investigation_note("x" * 5001, first)

    def test_deleting_investigation_removes_only_its_evidence(self):
        from db import evidence_store

        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)), \
                 patch.object(evidence_store, "get_db", lambda: _temporary_connection(db_path)):
                first = graph_store.list_investigations()["active_id"]
                second = graph_store.create_investigation("Второе расследование")["id"]
                evidence_store.create_evidence({
                    "title": "Материал первого дела",
                    "url": "https://example.org/first",
                    "investigation_id": first,
                })
                evidence_store.create_evidence({
                    "title": "Материал второго дела",
                    "url": "https://example.org/second",
                    "investigation_id": second,
                })

                graph_store.delete_investigation(first)

                remaining = evidence_store.list_evidence()["items"]
                self.assertEqual([item["title"] for item in remaining], ["Материал второго дела"])
                self.assertEqual(remaining[0]["investigation_id"], second)

    def test_accepts_phone_entity_type(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.merge_graph_data({
                    "nodes": [{"id": "phone:1", "type": "phone", "label": "+12025550123"}],
                    "edges": [],
                })
                self.assertEqual(saved["nodes"][0]["type"], "phone")

    def test_rejects_unknown_edge_endpoints(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                with self.assertRaises(ValueError):
                    graph_store.replace_graph_data({
                        "nodes": [{"id": "domain:root", "type": "domain", "label": "example.org"}],
                        "edges": [{"source": "domain:root", "target": "ip:missing", "label": "DNS A"}],
                    })

    def test_clear_removes_persisted_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                graph_store.merge_graph_data({
                    "nodes": [{"id": "domain:root", "type": "domain", "label": "example.org"}],
                    "edges": [],
                })
                cleared = graph_store.clear_graph_data()
                loaded = graph_store.get_graph_data()
                self.assertEqual(cleared["nodes"], [])
                self.assertEqual(loaded["nodes"], [])
                self.assertEqual(loaded["edges"], [])


    def test_cross_investigation_entities_are_read_only_and_type_aware(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                first = graph_store.list_investigations()["active_id"]
                graph_store.rename_investigation(first, "Первое дело")
                graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:first", "type": "domain", "label": "Example.org"},
                        {"id": "ip:first", "type": "ip", "label": "203.0.113.10"},
                        {"id": "domain:duplicate", "type": "domain", "label": "example.org"},
                    ],
                    "edges": [],
                }, first)
                second = graph_store.create_investigation("Второе дело")["id"]
                graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "domain:second", "type": "domain", "label": "example.org."},
                        {"id": "ip:second", "type": "ip", "label": "203.0.113.10"},
                    ],
                    "edges": [],
                }, second)
                third = graph_store.create_investigation("Третье дело")["id"]
                graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "email:third", "type": "email", "label": "example.org"},
                    ],
                    "edges": [],
                }, third)

                before_first = graph_store.get_graph_data(first)
                before_second = graph_store.get_graph_data(second)
                result = graph_store.get_cross_investigation_entities()
                after_first = graph_store.get_graph_data(first)
                after_second = graph_store.get_graph_data(second)

                self.assertEqual(result["investigations_compared"], 3)
                self.assertEqual(result["count"], 2)
                shared = {(item["type"], item["label"]): item for item in result["items"]}
                self.assertIn(("domain", "example.org"), shared)
                self.assertIn(("ip", "203.0.113.10"), shared)
                self.assertEqual(len(shared[("domain", "example.org")]["investigations"]), 2)
                self.assertEqual(len(shared[("ip", "203.0.113.10")]["investigations"]), 2)
                self.assertEqual(before_first["nodes"], after_first["nodes"])
                self.assertEqual(before_second["nodes"], after_second["nodes"])



    def test_account_identity_keeps_profiles_on_same_platform_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.merge_graph_data({
                    "nodes": [
                        {"id": "ok-account-one", "type": "account", "label": "Одноклассники · ID 10001",
                         "identity_key": "ok.ru:profile:10001", "details": "URL профиля: https://ok.ru/profile/10001"},
                        {"id": "ok-account-two", "type": "account", "label": "Одноклассники · ID 10002",
                         "identity_key": "ok.ru:profile:10002", "details": "URL профиля: https://ok.ru/profile/10002"},
                        {"id": "wa-account", "type": "account", "label": "WhatsApp · +15555550123",
                         "identity_key": "wa.me:15555550123"},
                        {"id": "phone-one", "type": "phone", "label": "+15555550123"},
                    ],
                    "edges": [{
                        "source": "wa-account", "target": "phone-one",
                        "label": "ссылка WhatsApp указывает на номер", "directed": True,
                    }],
                })
                accounts = [node for node in saved["nodes"] if node["type"] == "account"]
                self.assertEqual(len(accounts), 3)
                self.assertEqual({node.get("identity_key") for node in accounts}, {
                    "ok.ru:profile:10001", "ok.ru:profile:10002", "wa.me:15555550123",
                })
                self.assertEqual(len(saved["edges"]), 1)
                self.assertTrue(saved["edges"][0]["directed"])
                self.assertEqual(saved["edges"][0]["source"], "wa-account")
                self.assertEqual(saved["edges"][0]["target"], "phone-one")

    def test_legacy_wa_me_domain_is_promoted_and_linked_to_phone(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.merge_graph_data({
                    "nodes": [{
                        "id": "legacy-wa", "type": "domain", "label": "wa.me",
                        "details": "URL профиля: https://wa.me/15555550123",
                    }],
                    "edges": [],
                })
                account = next(node for node in saved["nodes"] if node["type"] == "account")
                phone = next(node for node in saved["nodes"] if node["type"] == "phone")
                edge = next(edge for edge in saved["edges"] if edge["source"] == account["id"])
                self.assertEqual(account["identity_key"], "wa.me:15555550123")
                self.assertEqual(phone["label"], "+15555550123")
                self.assertEqual(edge["target"], phone["id"])
                self.assertEqual(edge["label"], "ссылка WhatsApp указывает на номер")
                self.assertTrue(edge["directed"])

    def test_legacy_ok_profile_domain_is_promoted_to_unique_account(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                saved = graph_store.merge_graph_data({
                    "nodes": [{
                        "id": "legacy-ok", "type": "domain", "label": "ok.ru",
                        "details": "URL профиля: https://ok.ru/profile/910729659265",
                    }],
                    "edges": [],
                })
                account = next(node for node in saved["nodes"] if node["type"] == "account")
                self.assertEqual(account["label"], "Одноклассники · ID 910729659265")
                self.assertEqual(account["identity_key"], "ok.ru:profile:910729659265")
                self.assertFalse(any(node["type"] == "domain" and node["label"] == "ok.ru" for node in saved["nodes"]))


    def test_legacy_profile_nodes_are_promoted_on_first_graph_read(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                investigation_id = graph_store.list_investigations()["active_id"]
                legacy_graph = {
                    "nodes": [{
                        "id": "legacy-wa-read", "type": "domain", "label": "wa.me",
                        "details": "Ссылка мессенджера",
                        "provenance": {"source_url": "https://wa.me/992900587979"},
                        "x": 180, "y": 220,
                    }],
                    "edges": [],
                }
                with graph_store.get_db() as conn:
                    conn.execute(
                        "UPDATE investigation_graphs SET graph_json = ? WHERE investigation_id = ?",
                        (json.dumps(legacy_graph, ensure_ascii=False), investigation_id),
                    )
                loaded = graph_store.get_graph_data(investigation_id)
                account = next(node for node in loaded["nodes"] if node["type"] == "account")
                phone = next(node for node in loaded["nodes"] if node["type"] == "phone")
                edge = next(edge for edge in loaded["edges"] if edge["source"] == account["id"])
                self.assertEqual(account["identity_key"], "wa.me:992900587979")
                self.assertEqual(phone["label"], "+992900587979")
                self.assertEqual(edge["target"], phone["id"])
                self.assertTrue(edge["directed"])


    def test_legacy_merged_platform_node_splits_all_profile_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = str(Path(directory) / "graph.sqlite3")
            with patch.object(graph_store, "get_db", lambda: _temporary_connection(db_path)):
                investigation_id = graph_store.list_investigations()["active_id"]
                legacy_graph = {
                    "nodes": [
                        {"id": "person-legacy", "type": "person", "label": "Тестовый человек", "x": 100, "y": 100},
                        {
                            "id": "legacy-ok-merged", "type": "domain", "label": "ok.ru",
                            "details": "Профиль A: https://ok.ru/profile/10001\\nПрофиль B: https://ok.ru/profile/10002",
                            "x": 300, "y": 100,
                        },
                    ],
                    "edges": [{
                        "source": "person-legacy", "target": "legacy-ok-merged",
                        "label": "публичный профиль / ссылка", "directed": True,
                    }],
                }
                with graph_store.get_db() as conn:
                    conn.execute(
                        "UPDATE investigation_graphs SET graph_json = ? WHERE investigation_id = ?",
                        (json.dumps(legacy_graph, ensure_ascii=False), investigation_id),
                    )
                loaded = graph_store.get_graph_data(investigation_id)
                accounts = [node for node in loaded["nodes"] if node["type"] == "account"]
                self.assertEqual(
                    {node["identity_key"] for node in accounts},
                    {"ok.ru:profile:10001", "ok.ru:profile:10002"},
                )
                self.assertFalse(any(node["type"] == "domain" and node["label"] == "ok.ru" for node in loaded["nodes"]))
                account_ids = {node["id"] for node in accounts}
                person_edges = [
                    edge for edge in loaded["edges"]
                    if edge["source"] == "person-legacy" and edge["target"] in account_ids
                ]
                self.assertEqual(len(person_edges), 2)
                self.assertTrue(all(edge["directed"] for edge in person_edges))

if __name__ == "__main__":
    unittest.main()
