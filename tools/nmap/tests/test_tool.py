"""Regression tests for the Nmap adapter's empty-target and routing diagnostics."""
import sys
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.nmap.backend.tool import ToolNmap


EMPTY_XML = (
    '<?xml version="1.0"?><nmaprun>'
    '<runstats><hosts up="0" down="0" total="0"/></runstats>'
    '</nmaprun>'
)


class NmapDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.tool = ToolNmap()

    def test_route_failure_is_not_reported_as_success(self):
        nmap_result = CompletedProcess(
            args=["nmap"], returncode=0, stdout=EMPTY_XML,
            stderr="setup_target: failed to determine route to example.com (203.0.113.7)",
        )
        route_result = CompletedProcess(
            args=["ip", "route", "get", "203.0.113.7"], returncode=2,
            stdout="", stderr="RTNETLINK answers: Network is unreachable",
        )
        with patch("tools.nmap.backend.tool.shutil.which",
                   side_effect=["/usr/bin/nmap", "/usr/sbin/ip"]), \
             patch("tools.nmap.backend.tool.subprocess.run",
                   side_effect=[nmap_result, nmap_result, route_result]):
            result = self.tool.run({"authorized": True, "target": "example.com"})

        self.assertFalse(result["success"])
        self.assertIn("сетевой маршрут", result["error"])
        self.assertIn("Network is unreachable", result["error"])
        self.assertEqual(result["return_code"], 0)

    def test_zero_hosts_without_route_error_is_not_reported_as_success(self):
        nmap_result = CompletedProcess(
            args=["nmap"], returncode=0, stdout=EMPTY_XML, stderr="",
        )
        with patch("tools.nmap.backend.tool.shutil.which", return_value="/usr/bin/nmap"), \
             patch("tools.nmap.backend.tool.subprocess.run", return_value=nmap_result):
            result = self.tool.run({
                "authorized": True, "target": "192.0.2.10", "discovery": "no_ping",
            })

        self.assertFalse(result["success"])
        self.assertIn("total=0", result["error"])


if __name__ == "__main__":
    unittest.main()
