"""Regression tests for the Nmap adapter's empty-target and routing diagnostics."""
import sys
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

import importlib.util
MODULE_PATH = ROOT / "tools" / "nmap" / "backend" / "tool.py"
SPEC = importlib.util.spec_from_file_location("nmap_adapter_under_test", MODULE_PATH)
nmap_adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nmap_adapter)
ToolNmap = nmap_adapter.ToolNmap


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
        with patch.object(nmap_adapter.shutil, "which",
                   side_effect=["/usr/bin/nmap", "/usr/sbin/ip"]), \
             patch.object(nmap_adapter.subprocess, "run",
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
        with patch.object(nmap_adapter.shutil, "which", return_value="/usr/bin/nmap"), \
             patch.object(nmap_adapter.subprocess, "run", return_value=nmap_result):
            result = self.tool.run({
                "authorized": True, "target": "192.0.2.10", "discovery": "no_ping",
            })

        self.assertFalse(result["success"])
        self.assertIn("total=0", result["error"])

    def test_ping_only_mode_does_not_add_a_port_scan_type(self):
        xml = (
            '<?xml version="1.0"?><nmaprun><host>'
            '<status state="up"/><address addr="192.0.2.10" addrtype="ipv4"/>'
            '</host><runstats><hosts up="1" down="0" total="1"/></runstats></nmaprun>'
        )
        nmap_result = CompletedProcess(args=["nmap"], returncode=0, stdout=xml, stderr="")
        with patch.object(nmap_adapter.shutil, "which", return_value="/usr/bin/nmap"), \
             patch.object(nmap_adapter.subprocess, "run", return_value=nmap_result) as run:
            result = self.tool.run({
                "authorized": True, "target": "192.0.2.10", "discovery": "ping_only",
            })

        self.assertTrue(result["success"])
        command = run.call_args.args[0]
        self.assertIn("-sn", command)
        self.assertNotIn("-sT", command)
        self.assertNotIn("-sS", command)
        self.assertNotIn("-sU", command)
        self.assertNotIn("-p", command)


if __name__ == "__main__":
    unittest.main()
