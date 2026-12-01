"""Regression tests for free-only Phone Lookup and public name search."""
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))
MODULE_PATH = ROOT / "tools" / "phone-lookup" / "backend" / "tool.py"
SPEC = importlib.util.spec_from_file_location("phone_lookup_tool_under_test", MODULE_PATH)
PHONE_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PHONE_MODULE)


class FreePublicSearchTests(unittest.TestCase):
    def test_name_search_generates_free_manual_links_without_network(self):
        env = {
            "BRAVE_SEARCH_API_KEY": "must-not-be-used",
            "GOOGLE_CSE_API_KEY": "must-not-be-used",
            "GOOGLE_CSE_CX": "must-not-be-used",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(PHONE_MODULE, "urlopen", create=True) as urlopen:
            result = PHONE_MODULE._search_public_person("Иван Иванов", "Душанбе")
        self.assertEqual(result["status"], "manual_search_ready")
        self.assertEqual(result["provider"], "Бесплатные поисковые системы · ручной переход")
        self.assertGreaterEqual(len(result["search_links"]), 10)
        self.assertTrue(any("site:ok.ru" in item["query"] for item in result["search_links"]))
        self.assertTrue(any("bing.com" in item["url"] for item in result["search_links"]))
        urlopen.assert_not_called()

    def test_tajik_name_transliteration_is_generated_locally(self):
        variants = PHONE_MODULE._person_name_variants("Маҳмадов")
        self.assertIn("mahmadov", [value.casefold() for value in variants])

    def test_search_person_validates_name(self):
        tool = PHONE_MODULE.ToolPhoneLookup()
        self.assertFalse(tool.search_person("И")["success"])
        result = tool.search_person("Иван Иванов")
        self.assertTrue(result["success"])
        self.assertEqual(result["person_search"]["status"], "manual_search_ready")


class PhoneInfogaTests(unittest.TestCase):
    def test_not_installed_is_reported_without_running_a_process(self):
        with patch.object(PHONE_MODULE.shutil, "which", return_value=None):
            with patch.object(PHONE_MODULE.subprocess, "run") as run:
                result = PHONE_MODULE._run_phoneinfoga("+992900000000")
        self.assertEqual(result["status"], "not_installed")
        run.assert_not_called()

    def test_scan_uses_isolated_cwd_and_does_not_forward_api_keys(self):
        from types import SimpleNamespace

        completed = SimpleNamespace(returncode=0, stdout="scan output", stderr="")
        with patch.dict(os.environ, {
            "PATH": "/usr/bin",
            "BRAVE_SEARCH_API_KEY": "must-not-forward",
            "TWILIO_AUTH_TOKEN": "must-not-forward",
        }, clear=True):
            with patch.object(PHONE_MODULE.shutil, "which", return_value="/usr/bin/phoneinfoga"):
                with patch.object(PHONE_MODULE.subprocess, "run", return_value=completed) as run:
                    result = PHONE_MODULE._run_phoneinfoga("+992900000000")
        self.assertEqual(result["status"], "completed")
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["/usr/bin/phoneinfoga", "scan", "-n", "+992900000000"])
        self.assertEqual(kwargs["timeout"], 45)
        self.assertNotIn("BRAVE_SEARCH_API_KEY", kwargs["env"])
        self.assertNotIn("TWILIO_AUTH_TOKEN", kwargs["env"])
        self.assertTrue(Path(kwargs["cwd"]).name.startswith("osint-phoneinfoga-"))


class PhoneInputValidationTests(unittest.TestCase):
    def setUp(self):
        self.tool = PHONE_MODULE.ToolPhoneLookup()

    def test_phone_number_requires_international_plus_prefix(self):
        result = self.tool.run({"phone": "992900000000"})
        self.assertFalse(result["success"])
        self.assertIn("международном формате", result["error"])

    def test_phone_number_rejects_overlong_input_before_parsing(self):
        result = self.tool.run({"phone": "+" + ("1" * 40)})
        self.assertFalse(result["success"])
        self.assertIn("Слишком длинный ввод", result["error"])

    def test_phone_number_rejects_empty_input(self):
        result = self.tool.run({"phone": ""})
        self.assertFalse(result["success"])
        self.assertIn("международном формате", result["error"])


if __name__ == "__main__":
    unittest.main()
