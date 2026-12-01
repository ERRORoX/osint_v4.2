"""Tests for cross-platform dependency installation."""
import unittest
from unittest.mock import patch

from backend import tool_manager


class ToolManagerTests(unittest.TestCase):
    def test_linux_package_names_are_mapped(self):
        manifest = {"dependencies": {"system": ["whois"]}}
        with patch.object(tool_manager, "_package_manager", return_value=("apt-get", "/usr/bin/apt-get", ["install", "-y"])):
            self.assertEqual(tool_manager._system_packages(manifest, "domain-search"), ["whois"])

    def test_manifest_system_dependencies_are_included(self):
        manifest = {
            "enabled": True,
            "status": "integrated",
            "name": "Example",
            "entrypoints": {"backend_adapter": "tools/example/backend/tool.py"},
            "dependencies": {"python": [], "system": ["nmap"]},
        }
        # Exercise the package mapping independently of the host's installed tools.
        with patch.object(tool_manager, "_package_manager", return_value=("apt-get", "/usr/bin/apt-get", ["install", "-y"])):
            self.assertEqual(tool_manager._system_packages(manifest, "example"), ["nmap"])

    def test_known_binary_packages_have_distribution_mappings(self):
        self.assertEqual(tool_manager.PACKAGE_NAMES["exiftool"]["apt"], "libimage-exiftool-perl")
        self.assertEqual(tool_manager.PACKAGE_NAMES["tesseract"]["apt"], "tesseract-ocr")
        self.assertIn("pacman", tool_manager.PACKAGE_NAMES["whois"])

    def test_photo_workspace_frontend_manifest_is_in_dependency_inventory(self):
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            tools_dir = Path(temp) / "tools" / "photo-workspace"
            tools_dir.mkdir(parents=True)
            (tools_dir / "manifest.json").write_text(json.dumps({
                "id": "photo-workspace",
                "name": "Photo Workspace",
                "status": "integrated",
                "enabled": True,
                "entrypoints": {"page_url": "/modules/photo-workspace/"},
                "dependencies": {"python": ["Pillow", "pytesseract", "pyzbar"], "system": ["tesseract", "libzbar"]},
            }), encoding="utf-8")
            with patch.object(tool_manager, "ROOT", Path(temp) / "tools" / ".."), \
                 patch.object(tool_manager, "_installed", return_value={"pillow"}), \
                 patch.object(tool_manager, "_package_manager", return_value=("apt-get", "/usr/bin/apt-get", ["install", "-y"])), \
                 patch.object(tool_manager.shutil, "which", side_effect=lambda name: "/usr/bin/tesseract" if name == "tesseract" else None), \
                 patch.object(tool_manager.ctypes.util, "find_library", return_value=None):
                rows = tool_manager.inspect_tools()
            photo = next(row for row in rows if row["id"] == "photo-workspace")
            self.assertEqual(photo["missing_packages"], ["pytesseract", "pyzbar"])
            self.assertEqual(photo["missing_binaries"], ["libzbar"])
            self.assertEqual(photo["missing_system_packages"], ["tesseract-ocr", "libzbar0"])


    def test_tesseract_language_packages_are_mapped_for_kali_and_common_linux(self):
        expected = {
            "apt": ("tesseract-ocr-rus", "tesseract-ocr-eng"),
            "dnf": ("tesseract-langpack-rus", "tesseract-langpack-eng"),
            "pacman": ("tesseract-data-rus", "tesseract-data-eng"),
        }
        for manager, packages in expected.items():
            with self.subTest(manager=manager):
                with patch.object(tool_manager, "_package_manager", return_value=(manager, "/usr/bin/" + manager, [])):
                    mapped = tool_manager._system_packages(
                        {"dependencies": {"system": ["tesseract-lang-rus", "tesseract-lang-eng"]}},
                        "example",
                    )
                self.assertEqual(mapped, list(packages))

    def test_core_dependency_inventory_detects_missing_tesseract_languages(self):
        with patch.object(tool_manager, "_package_manager", return_value=("apt-get", "/usr/bin/apt-get", ["install", "-y"])), \
             patch.object(tool_manager.shutil, "which", return_value="/usr/bin/tesseract"), \
             patch.object(tool_manager.subprocess, "run", return_value=type("Proc", (), {"stdout": "List of available languages in /usr/share/tessdata/ (2):" + chr(10) + "eng" + chr(10)})()):
            row = tool_manager._inspect_project_requirements()
        self.assertEqual(row["missing_binaries"], ["tesseract-lang-rus"])
        self.assertEqual(row["missing_system_packages"], ["tesseract-ocr-rus"])
        self.assertEqual(row["status"], "missing")

    def test_core_dependency_inventory_detects_missing_tesseract_binary(self):
        with patch.object(tool_manager, "_package_manager", return_value=("apt-get", "/usr/bin/apt-get", ["install", "-y"])), \
             patch.object(tool_manager.shutil, "which", return_value=None):
            row = tool_manager._inspect_project_requirements()
        self.assertEqual(row["missing_binaries"], ["tesseract"])
        self.assertEqual(row["missing_system_packages"], ["tesseract-ocr"])

    def test_settings_api_exposes_managed_install(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        source = (root / "backend" / "tool_manager.py").read_text(encoding="utf-8")
        self.assertIn("def _run_system_install", source)
        self.assertIn("pkexec", source)
        self.assertIn("sudo", source)


if __name__ == "__main__":
    unittest.main()
