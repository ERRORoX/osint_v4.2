"""Unit tests for the embedded SpiderFoot scan manager."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import spiderfoot_manager as manager


class SpiderFootManagerTests(unittest.TestCase):
    def test_decode_events_accepts_complete_and_partial_json_stream(self):
        complete = '[{"type":"IP_ADDRESS","data":"8.8.8.8"},{"type":"DOMAIN_NAME","data":"example.com"}]'
        partial = '[{"type":"IP_ADDRESS","data":"8.8.8.8"}, {"type":"DOMAIN_NAME"'
        self.assertEqual(len(manager._decode_events(complete)), 2)
        self.assertEqual(manager._decode_events(partial), [{"type": "IP_ADDRESS", "data": "8.8.8.8"}])

    def test_normalise_event_keeps_source_and_module_fields(self):
        event = {
            "type": "IP_ADDRESS", "data": "8.8.8.8", "source": "example.com",
            "module": "sfp_dnsresolve", "sourceData": "A record", "generated": 123,
        }
        result = manager._normalise_event(event)
        self.assertEqual(result["type"], "IP_ADDRESS")
        self.assertEqual(result["data"], "8.8.8.8")
        self.assertEqual(result["source"], "example.com")
        self.assertEqual(result["module"], "sfp_dnsresolve")
        self.assertEqual(result["source_data"], "A record")

    def test_summary_counts_event_types_and_modules(self):
        events = [
            {"type": "IP_ADDRESS", "module": "sfp_dnsresolve"},
            {"type": "IP_ADDRESS", "module": "sfp_dnsresolve"},
            {"type": "DOMAIN_NAME", "module": "sfp_dns"},
        ]
        summary = manager._summary(events)
        self.assertEqual(summary["events"], 3)
        self.assertEqual(summary["unique_types"], 2)
        self.assertEqual(summary["unique_modules"], 2)
        self.assertEqual(summary["by_type"]["IP_ADDRESS"], 2)

    def test_startup_recovery_marks_interrupted_scan_failed_and_preserves_events(self):
        with tempfile.TemporaryDirectory() as directory:
            scan_root = Path(directory)
            scan_id = "a" * 32
            scan_path = scan_root / (scan_id + ".json")
            stdout_path = scan_root / (scan_id + ".stdout.tmp")
            event = {"type": "PHONE_NUMBER", "data": "+10000000000", "module": "sfp_example"}
            stdout_path.write_text(json.dumps([event]), encoding="utf-8")
            scan_path.write_text(json.dumps({
                "id": scan_id,
                "status": "running",
                "stdout_path": str(stdout_path),
                "pid": 12345,
                "events": [],
            }), encoding="utf-8")
            with patch.object(manager, "SCAN_ROOT", scan_root), patch.object(manager, "_managed_process_ids", return_value=[]):
                manager._recover_interrupted_scans()
            saved = json.loads(scan_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["status"], "failed")
            self.assertIsNone(saved["pid"])
            self.assertEqual(saved["event_count"], 1)
            self.assertEqual(saved["events"][0]["data"], "+10000000000")
            self.assertFalse(stdout_path.exists())

    def test_job_file_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            manager._job_file("../outside")

    def test_catalog_parses_module_and_event_type_lists(self):
        calls = [
            SimpleNamespace(returncode=0, stdout="sfp_dnsresolve          DNS Resolver\n", stderr=""),
            SimpleNamespace(returncode=0, stdout="IP_ADDRESS               IP Address\n", stderr=""),
        ]
        with patch.object(manager, "_run_cli", side_effect=calls), patch.object(manager, "_CATALOG", None):
            result = manager.get_spiderfoot_catalog(force=True)
        self.assertTrue(result["success"])
        self.assertEqual(result["modules"], [{"id": "sfp_dnsresolve", "description": "DNS Resolver"}])
        self.assertEqual(result["event_types"], [{"id": "IP_ADDRESS", "description": "IP Address"}])


if __name__ == "__main__":
    unittest.main()
