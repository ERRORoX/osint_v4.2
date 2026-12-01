"""Tests for the privacy-preserving Phone Lookup module."""
import importlib.util
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

MODULE_PATH = ROOT / "tools" / "phone-lookup" / "backend" / "tool.py"
SPEC = importlib.util.spec_from_file_location("phone_lookup_tool_under_test", MODULE_PATH)
PHONE_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PHONE_MODULE)


class PhoneLookupSearchTests(unittest.TestCase):
    def _response(self, payload):
        return io.BytesIO(json.dumps(payload).encode("utf-8"))

    def test_person_search_reports_unconfigured_without_network(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(PHONE_MODULE, "urlopen") as urlopen:
            result = PHONE_MODULE._search_public_person("Иван Иванов", "Душанбе")

        self.assertFalse(result["configured"])
        self.assertEqual(result["status"], "not_configured")
        self.assertEqual(result["results"], [])
        self.assertEqual(result["platform_results"], {"ok_ru": []})
        urlopen.assert_not_called()

    def test_brave_person_search_queries_public_sources_and_deduplicates(self):
        payload = {"web": {"results": [{
            "title": "Public contact page",
            "url": "https://example.org/contact",
            "description": "Publicly indexed contact reference",
        }]}}
        with patch.dict(os.environ, {"BRAVE_SEARCH_API_KEY": "test-token"}, clear=True):
            with patch.object(PHONE_MODULE, "urlopen", side_effect=lambda *a, **k: self._response(payload)) as urlopen:
                with patch.object(PHONE_MODULE.time, "sleep") as sleep:
                    result = PHONE_MODULE._search_public_person("Иван Иванов", "Душанбе")

        self.assertEqual(result["provider"], "Brave Search")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(result["services"]), 17)
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["url"], "https://example.org/contact")
        self.assertEqual(result["results"][0]["domain"], "example.org")
        self.assertEqual(result["results"][0]["confidence"], "низкая")
        self.assertIn("retrieved_at", result["results"][0])
        self.assertEqual(urlopen.call_count, 17)
        self.assertEqual(sleep.call_count, 16)

        first_request = urlopen.call_args_list[0].args[0]
        self.assertEqual(first_request.get_header("X-subscription-token"), "test-token")
        query = parse_qs(urlparse(first_request.full_url).query)["q"][0]
        self.assertIn("Иван Иванов", query)
        self.assertIn("Душанбе", query)
        queries = [
            parse_qs(urlparse(call.args[0].full_url).query)["q"][0]
            for call in urlopen.call_args_list
        ]
        self.assertTrue(any("site:ok.ru" in query for query in queries))
        self.assertTrue(any("site:linkedin.com" in query for query in queries))
        self.assertTrue(any("filetype:pdf" in query for query in queries))

    def test_legacy_google_cse_remains_supported_for_person_search(self):
        payload = {"items": [{
            "title": "Legacy result",
            "link": "https://example.net/page",
            "snippet": "A public page",
        }]}
        env = {"GOOGLE_CSE_API_KEY": "legacy-key", "GOOGLE_CSE_CX": "engine-id"}
        with patch.dict(os.environ, env, clear=True):
            with patch.object(PHONE_MODULE, "urlopen", side_effect=lambda *a, **k: self._response(payload)) as urlopen:
                result = PHONE_MODULE._search_public_person("Иван Иванов")

        self.assertEqual(result["provider"], "Google Custom Search")
        self.assertEqual(result["results"][0]["title"], "Legacy result")
        self.assertEqual(urlopen.call_count, 17)
        params = parse_qs(urlparse(urlopen.call_args_list[0].args[0].full_url).query)
        self.assertEqual(params["key"], ["legacy-key"])
        self.assertEqual(params["cx"], ["engine-id"])

    def test_brave_is_preferred_when_both_providers_are_configured(self):
        with patch.dict(os.environ, {
            "BRAVE_SEARCH_API_KEY": "brave-token",
            "GOOGLE_CSE_API_KEY": "legacy-key",
            "GOOGLE_CSE_CX": "engine-id",
        }, clear=True):
            with patch.object(PHONE_MODULE, "urlopen", side_effect=OSError("offline")) as urlopen:
                with patch.object(PHONE_MODULE.time, "sleep"):
                    result = PHONE_MODULE._search_public_person("Иван Иванов")

        self.assertEqual(result["provider"], "Brave Search")
        self.assertEqual(result["status"], "provider_error")
        self.assertEqual(urlopen.call_count, 17)
        self.assertTrue(all(item["status"] == "error" for item in result["services"]))

    def test_public_person_search_exposes_ok_ru_results(self):
        payload = {"web": {"results": [{
            "title": "Public OK profile",
            "url": "https://ok.ru/profile/123",
            "description": "Publicly indexed profile",
        }]}}
        def response_for_ok_query(request, *args, **kwargs):
            query = parse_qs(urlparse(request.full_url).query)["q"][0]
            return self._response(payload if "site:ok.ru" in query else {"web": {"results": []}})

        with patch.dict(os.environ, {"BRAVE_SEARCH_API_KEY": "test-token"}, clear=True):
            with patch.object(PHONE_MODULE, "urlopen", side_effect=response_for_ok_query):
                with patch.object(PHONE_MODULE.time, "sleep"):
                    result = PHONE_MODULE._search_public_person("Иван Иванов", "Душанбе")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(len(result["platform_results"]["ok_ru"]), 1)
        self.assertEqual(result["platform_results"]["ok_ru"][0]["domain"], "ok.ru")
        self.assertEqual(result["results"][0]["confidence"], "низкая")

    def test_person_search_validates_name(self):
        tool = PHONE_MODULE.ToolPhoneLookup()
        result = tool.search_person("И")
        self.assertFalse(result["success"])
        self.assertIn("имя или ФИО", result["error"])


class TwilioLookupTests(unittest.TestCase):
    def _response(self, payload):
        return io.BytesIO(json.dumps(payload).encode("utf-8"))

    def test_twilio_lookup_is_not_configured_without_credentials(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(PHONE_MODULE, "urlopen") as urlopen:
            result = PHONE_MODULE._twilio_lookup("+992900000000")
        self.assertEqual(result["status"], "not_configured")
        urlopen.assert_not_called()

    def test_twilio_lookup_uses_official_endpoint_and_line_type_field(self):
        payload = {"line_type_intelligence": {
            "type": "mobile", "carrier_name": "Example Carrier",
            "mobile_country_code": "436", "mobile_network_code": "02"
        }}
        env = {"TWILIO_ACCOUNT_SID": "AC-test", "TWILIO_AUTH_TOKEN": "test-secret"}
        with patch.dict(os.environ, env, clear=True):
            with patch.object(PHONE_MODULE, "urlopen", return_value=self._response(payload)) as urlopen:
                result = PHONE_MODULE._twilio_lookup("+992900000000")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["line_type"], "mobile")
        self.assertEqual(result["carrier"], "Example Carrier")
        request = urlopen.call_args.args[0]
        self.assertIn("lookups.twilio.com/v2/PhoneNumbers/%2B992900000000", request.full_url)
        self.assertEqual(request.get_header("Authorization").split()[0], "Basic")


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
