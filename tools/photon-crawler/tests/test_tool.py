"""Offline validation tests for the Photon panel adapter."""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))
MODULE_PATH = ROOT / "tools" / "photon-crawler" / "backend" / "tool.py"
SPEC = importlib.util.spec_from_file_location("photon_panel_adapter_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhotonAdapterTests(unittest.TestCase):
    def test_rejects_ip_literal_targets_without_network_access(self):
        for value in ("127.0.0.1", "https://192.168.1.1", "https://[::1]"):
            with self.subTest(value=value):
                url, error = MODULE._target_url(value)
                self.assertIsNone(url)
                self.assertTrue(error)

    def test_rejects_non_http_schemes(self):
        url, error = MODULE._target_url("ftp://example.com")
        self.assertIsNone(url)
        self.assertIn("HTTP/HTTPS", error)

    def test_rejects_credentials_in_target_url(self):
        url, error = MODULE._target_url("https://user:pass@example.com")
        self.assertIsNone(url)
        self.assertIn("HTTP/HTTPS", error)

    def test_rejects_localhost_and_single_label_hosts(self):
        for value in ("localhost", "http://intranet"):
            with self.subTest(value=value):
                url, error = MODULE._target_url(value)
                self.assertIsNone(url)
                self.assertIsNotNone(error)

    def test_tool_rejects_ip_before_attempting_crawl(self):
        result = MODULE.ToolPhotonCrawler().run({"domain": "127.0.0.1"})
        self.assertFalse(result["success"])
        self.assertIn("доменное имя", result["error"])


if __name__ == "__main__":
    unittest.main()
