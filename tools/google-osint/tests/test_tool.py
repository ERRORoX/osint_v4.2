"""Isolated contract tests for Google OSINT; no external network calls."""
import sys
import unittest
from unittest.mock import Mock, patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from tools.tool_google_osint import ToolGoogleOsint


class GoogleOsintModuleTests(unittest.TestCase):
    def setUp(self):
        self.tool = ToolGoogleOsint()

    def test_tool_contract(self):
        self.assertEqual(self.tool.tool_id, "google-osint")

    def test_rejects_invalid_email_before_loading_helpers(self):
        result = self.tool.run({"email": "not-an-email", "authorized": True})
        self.assertFalse(result["success"])
        self.assertIn("email", result.get("error", "").lower())

    def test_requires_explicit_authorization(self):
        result = self.tool.run({"email": "user@example.com"})
        self.assertFalse(result["success"])
        self.assertIn("разрешение", result.get("error", "").lower())

    def test_requires_at_least_one_helper_after_authorization(self):
        result = self.tool.run({
            "email": "user@example.com",
            "authorized": True,
            "run_holehe": False,
            "run_h8mail": False,
            "run_emailrep": False,
        })
        self.assertFalse(result["success"])
        self.assertIn("включите", result.get("error", "").lower())


    @patch("requests.get")
    def test_emailrep_rate_limit_is_reported_separately(self, mock_get):
        response = Mock()
        response.status_code = 429
        response.headers = {"Retry-After": "60"}
        mock_get.return_value = response
        result = self.tool.run({
            "email": "user@example.com",
            "authorized": True,
            "run_holehe": False,
            "run_h8mail": False,
            "run_emailrep": True,
        })
        item = result["results"]["emailrep"]
        self.assertEqual(item["status"], "rate_limited")
        self.assertIn("HTTP 429", item["output"])
        self.assertEqual(result["summary"]["rate_limited"], 1)
        self.assertTrue(result["partial"])
        mock_get.assert_called_once()

    @patch("requests.get")
    def test_emailrep_runs_without_api_key(self, mock_get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "reputation": "high",
            "suspicious": False,
            "references": 2,
            "details": {"blacklisted": False, "disposable": False},
        }
        mock_get.return_value = response
        result = self.tool.run({
            "email": "user@example.com",
            "authorized": True,
            "run_holehe": False,
            "run_h8mail": False,
            "run_emailrep": True,
        })
        self.assertTrue(result["results"]["emailrep"]["success"])
        self.assertIn("reputation", result["results"]["emailrep"]["output"])
        mock_get.assert_called_once()

if __name__ == "__main__":
    unittest.main()
