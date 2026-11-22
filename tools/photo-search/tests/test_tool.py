"""Isolated contract tests for Photo Search."""
import base64
import io
import struct
import sys
import unittest
import zlib
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from tools.tool_photo_search import ToolPhotoSearch


class PhotoSearchModuleTests(unittest.TestCase):
    def setUp(self):
        self.tool = ToolPhotoSearch()

    def test_tool_contract(self):
        self.assertEqual(self.tool.tool_id, "photo-search")

    def test_rejects_empty_image_without_network_access(self):
        result = self.tool.run({"image_base64": ""})
        self.assertFalse(result["success"])
        self.assertIn("изображение", result.get("error", "").lower())

    def test_rejects_invalid_image_without_network_access(self):
        result = self.tool.run({"image_base64": "not-an-image"})
        self.assertFalse(result["success"])


    def test_analyzes_valid_uploaded_image(self):
        buffer = io.BytesIO()
        Image.new("RGB", (16, 12), "white").save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        result = self.tool.run({"image_base64": encoded, "filename": "sample.png"})
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(result["meta"]["width"], 16)
        self.assertEqual(result["meta"]["height"], 12)
        self.assertIn("sha256", result["hashes"])
        self.assertIn("phash", result["perceptual"])
        self.assertRegex(result["perceptual"]["phash"], r"^phash8_[0-9a-f]{16}$")

    def _encoded_image(self, color="white", size=(16, 12), fmt="PNG"):
        buffer = io.BytesIO()
        Image.new("RGB", size, color).save(buffer, format=fmt)
        return base64.b64encode(buffer.getvalue()).decode("ascii")

    def test_local_compare_detects_exact_duplicates(self):
        encoded = self._encoded_image()
        result = self.tool.run({"compare_images": [
            {"filename": "one.png", "image_base64": encoded},
            {"filename": "copy.png", "image_base64": encoded},
        ]})
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(result["compared"], 2)
        self.assertEqual(result["exact_match_count"], 1)
        self.assertEqual(result["matches"][0]["type"], "exact")
        self.assertIn("локально", result["privacy"])

    def test_local_compare_finds_reencoded_visual_match(self):
        result = self.tool.run({"compare_images": [
            {"filename": "one.png", "image_base64": self._encoded_image(fmt="PNG")},
            {"filename": "reencoded.jpg", "image_base64": self._encoded_image(fmt="JPEG")},
        ]})
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(result["visual_match_count"], 1)
        self.assertEqual(result["matches"][0]["type"], "visual")

    def test_local_compare_rejects_single_image_and_invalid_threshold(self):
        one = {"filename": "one.png", "image_base64": self._encoded_image()}
        self.assertFalse(self.tool.run({"compare_images": [one]})["success"])
        self.assertFalse(self.tool.run({"compare_images": [one, one], "threshold": 99})["success"])

    def test_forensics_returns_channel_statistics_and_hex_preview(self):
        buffer = io.BytesIO()
        Image.new("RGB", (32, 24), (120, 80, 40)).save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        result = self.tool.run({"image_base64": encoded, "forensics": True})
        self.assertTrue(result["success"], result.get("error"))
        self.assertEqual(result["mode"], "image_forensics")
        self.assertEqual(result["image"]["width"], 32)
        self.assertEqual(len(result["histograms"]["red"]), 16)
        self.assertIn("preview", result["hex"])
        self.assertFalse(result["ela"]["available"])

    def test_forensics_generates_ela_for_jpeg(self):
        buffer = io.BytesIO()
        Image.new("RGB", (32, 24), (120, 80, 40)).save(buffer, format="JPEG", quality=95)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        result = self.tool.run({"image_base64": encoded, "forensics": True})
        self.assertTrue(result["success"], result.get("error"))
        self.assertTrue(result["ela"]["available"])
        self.assertTrue(result["ela"]["preview"].startswith("data:image/png;base64,"))

    def test_rejects_invalid_base64(self):
        result = self.tool.run({"image_base64": "%%%not-base64%%%"})
        self.assertFalse(result["success"])
        self.assertIn("Base64", result.get("error", ""))

    def test_rejects_image_over_pixel_limit_before_decoding(self):
        width = height = 7000
        ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)

        def png_chunk(tag, data):
            payload = tag + data
            return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)

        png_header = (
            b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(b"\x00"))
            + png_chunk(b"IEND", b"")
        )
        encoded = base64.b64encode(png_header).decode("ascii")
        result = self.tool.run({"image_base64": encoded})
        self.assertFalse(result["success"])
        self.assertIn("40 мегапикселей", result.get("error", ""))


if __name__ == "__main__":
    unittest.main()
