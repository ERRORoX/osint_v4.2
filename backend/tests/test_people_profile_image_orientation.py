"""Tests for EXIF orientation normalization of People Database uploads."""
from __future__ import annotations

import sys
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from db.image_utils import normalize_image_orientation


class PeopleProfileImageOrientationTests(unittest.TestCase):
    def test_rotates_pixels_and_clears_orientation_tag(self):
        image = Image.new("RGB", (40, 20), (30, 120, 210))
        exif = image.getexif()
        exif[274] = 6  # Rotate 90 degrees clockwise for display.
        source = BytesIO()
        image.save(source, format="JPEG", exif=exif.tobytes())

        normalized = normalize_image_orientation(source.getvalue(), "portrait.jpg")

        with Image.open(BytesIO(normalized)) as result:
            self.assertEqual(result.size, (20, 40))
            self.assertNotEqual(result.getexif().get(274), 6)

    def test_returns_non_image_and_unoriented_files_unchanged(self):
        raw = b"not an image"
        self.assertEqual(normalize_image_orientation(raw, "notes.txt"), raw)

        image = Image.new("RGB", (12, 8), (10, 20, 30))
        source = BytesIO()
        image.save(source, format="JPEG")
        raw_image = source.getvalue()
        self.assertEqual(normalize_image_orientation(raw_image, "landscape.jpg"), raw_image)

    def test_preserves_gps_exif_metadata(self):
        image = Image.new("RGB", (40, 20), (30, 120, 210))
        exif = image.getexif()
        exif[274] = 6
        exif[34853] = {1: "N", 2: (12.0, 34.0)}
        source = BytesIO()
        image.save(source, format="JPEG", exif=exif.tobytes())

        normalized = normalize_image_orientation(source.getvalue(), "gps-photo.jpg")

        with Image.open(BytesIO(normalized)) as result:
            gps = result.getexif().get_ifd(34853)
            self.assertEqual(gps.get(1), "N")
            self.assertEqual(gps.get(2), (12.0, 34.0))


if __name__ == "__main__":
    unittest.main()
