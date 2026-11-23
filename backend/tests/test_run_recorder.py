"""Tests for privacy-aware central run recording."""
import base64
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db import run_recorder


class RunRecorderTests(unittest.TestCase):
    def test_image_payload_is_archived_and_removed_from_run_params(self):
        png = bytes.fromhex("89504e470d0a1a0a") + b"sample"
        encoded = base64.b64encode(png).decode("ascii")
        saved_attachment = {
            "id": "a" * 32,
            "original_name": "evidence.png",
            "media_type": "image/png",
            "size_bytes": len(png),
            "sha256": "b" * 64,
        }
        with patch.object(run_recorder, "save_attachment_bytes", return_value=saved_attachment), \
             patch.object(run_recorder, "save_run", return_value=17) as save:
            run_id = run_recorder.record_tool_run(
                "photo-ocr",
                {"image_base64": encoded, "filename": "evidence.png"},
                {"success": True, "text": "example"},
                investigation_id="case-1",
            )
        self.assertEqual(run_id, 17)
        params = save.call_args.args[1]
        self.assertEqual(params["image_base64"]["attachment_id"], "a" * 32)
        self.assertNotIn(encoded, repr(params))

    def test_credentials_and_payment_card_numbers_are_redacted(self):
        card = "4111111111111111"
        with patch.object(run_recorder, "save_run", return_value=1) as save:
            run_recorder.record_tool_run(
                "sample",
                {"password": "do-not-store", "card_number": card, "query": "test"},
                {"success": True, "output": "password=do-not-store"},
            )
        params = save.call_args.args[1]
        result = save.call_args.args[2]
        self.assertEqual(params["password"], "[REDACTED]")
        self.assertEqual(params["card_number"], "[REDACTED]")
        self.assertNotIn(card, repr(params))
        self.assertNotIn("do-not-store", repr(result))

    def test_remote_image_url_is_kept_as_a_reference(self):
        url = "https://example.org/photo.jpg"
        with patch.object(run_recorder, "save_run", return_value=1) as save:
            run_recorder.record_tool_run("photo-ai", {"image_url": url}, {"success": True})
        self.assertEqual(save.call_args.args[1]["image_url"], url)


if __name__ == "__main__":
    unittest.main()
