"""Isolated tests for the canonical Domain Search module."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from tools.tool_domain_search import ToolDomainSearch, _MODULE
from modules import DomainSearch, run_domain_search


class DomainSearchModuleTests(unittest.TestCase):
    def setUp(self):
        self.tool = ToolDomainSearch()

    def test_tool_contract(self):
        self.assertEqual(self.tool.tool_id, "domain-search")

    def test_rejects_invalid_domain_without_network_access(self):
        result = self.tool.run({"domain": "not-a-domain"})
        self.assertFalse(result["success"])
        self.assertTrue(result.get("error"))

    def test_legacy_modules_import_is_preserved(self):
        self.assertTrue(DomainSearch)
        self.assertTrue(run_domain_search)

    def test_normalizes_domain(self):
        normalize = _MODULE.DOMAIN_MODULE._normalize_domain
        self.assertEqual(normalize("https://www.example.com/path"), "example.com")
        self.assertEqual(normalize("example.com:8443/path?x=1"), "example.com")
        self.assertEqual(normalize("example.com?ref=campaign"), "example.com")
        self.assertEqual(normalize("https://пример.рф/"), "xn--e1afmkfd.xn--p1ai")
        self.assertEqual(normalize("not a valid host"), "")

    def test_rejects_ip_and_malformed_hostnames(self):
        validate = _MODULE.DOMAIN_MODULE._validate_domain
        for value in ("127.0.0.1", "example..com", "-bad.example", "bad-.example", "example.c"):
            with self.subTest(value=value):
                self.assertFalse(validate(value)[0])

    def test_accepts_normalized_url_and_idn_domain(self):
        validate = _MODULE.DOMAIN_MODULE._validate_domain
        self.assertTrue(validate("https://www.example.com:443/path")[0])
        self.assertTrue(validate("пример.рф")[0])

    def test_full_analysis_uses_all_sources_without_network(self):
        from unittest.mock import patch

        logic = _MODULE.DOMAIN_MODULE
        with (
            patch.object(logic, "_get_ip", return_value="203.0.113.10"),
            patch.object(logic, "_whois", return_value={
                "success": True, "message": "ok",
                "data": {"Registrar": "Example Registrar"},
                "full_text": "Registrar: Example Registrar",
            }),
            patch.object(logic, "_nic_tj_whois", return_value={
                "success": True, "message": "ok", "source_url": "https://www.nic.tj/cgi/whois2?imei",
                "rows": [{"field": "domain name", "value": "imei.tj"}, {"field": "company", "value": "LLC Network Solutions"}],
            }),
            patch.object(logic, "_dns_records", return_value={
                "success": True, "records": {"A": ["203.0.113.10"], "MX": [{"host": "mail.example.com", "priority": 10}]},
            }),
            patch.object(logic, "_ssl_info", return_value={
                "success": True, "is_valid": True, "message": "Сертификат действителен",
                "issuer": "Example CA", "valid_to": "Dec 31 23:59:59 2030 GMT", "days_left": 1000,
            }),
            patch.object(logic, "_crtsh", return_value={
                "success": True, "message": "Найдено записей: 1", "names": ["www.example.com"],
            }),
        ):
            result = self.tool.run({"domain": "example.com"})

        self.assertTrue(result["success"], result.get("error"))
        output = result["output"]
        for section in ("WHOIS", "NIC.TJ WHOIS", "LLC Network Solutions", "DNS записи", "SSL сертификат", "crt.sh", "www.example.com"):
            with self.subTest(section=section):
                self.assertIn(section, output)
        self.assertEqual(result["sections"]["domain"], "example.com")
        self.assertEqual(result["sections"]["ip"], "203.0.113.10")
        self.assertEqual(result["sections"]["nic_tj_whois"]["rows"][0]["value"], "imei.tj")

    def test_analysis_handles_unavailable_sources_without_crashing(self):
        from unittest.mock import patch

        logic = _MODULE.DOMAIN_MODULE
        with (
            patch.object(logic, "_get_ip", return_value=None),
            patch.object(logic, "_whois", return_value={
                "success": False, "message": "WHOIS timeout", "data": None, "full_text": None,
            }),
            patch.object(logic, "_nic_tj_whois", return_value={
                "success": False, "message": "NIC.TJ timeout", "rows": [], "source_url": "https://www.nic.tj/whois.html",
            }),
            patch.object(logic, "_dns_records", return_value={"success": False, "records": None}),
            patch.object(logic, "_ssl_info", return_value={
                "success": False, "is_valid": False, "message": "Connection timeout",
            }),
            patch.object(logic, "_crtsh", return_value={
                "success": False, "message": "HTTP timeout", "names": [],
            }),
        ):
            result = self.tool.run({"domain": "example.com"})

        self.assertTrue(result["success"], result.get("error"))
        self.assertIn("WHOIS timeout", result["output"])
        self.assertIn("Connection timeout", result["output"])
        self.assertIn("HTTP timeout", result["output"])

    def test_unexpected_analysis_exception_is_reported(self):
        from unittest.mock import patch

        with patch.object(_MODULE.DOMAIN_MODULE, "run_domain_search", side_effect=RuntimeError("test failure")):
            result = self.tool.run({"domain": "example.com"})

        self.assertFalse(result["success"])
        self.assertIn("test failure", result["error"])


if __name__ == "__main__":
    unittest.main()
