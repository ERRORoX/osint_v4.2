import unittest
from unittest.mock import MagicMock, patch

from backend.db.pdf_text_extractor import extract_pdf_pages


class PdfOcrFallbackTests(unittest.TestCase):
    def _page(self, text=""):
        page = MagicMock()
        page.get_text.return_value = text
        pixmap = MagicMock()
        pixmap.tobytes.return_value = b"fake-png"
        page.get_pixmap.return_value = pixmap
        return page

    def test_uses_embedded_text_without_invoking_ocr(self):
        page = self._page("Иванов Иван +7 999 123-45-67")
        with patch.dict("sys.modules", {"pytesseract": MagicMock(), "PIL": MagicMock()}):
            result = extract_pdf_pages([page], MagicMock())
        self.assertEqual(result["pages"][0]["text"], "Иванов Иван +7 999 123-45-67")
        self.assertEqual(result["ocr_attempted"], 0)

    def test_ocr_is_used_for_scanned_page(self):
        page = self._page("")
        tess = MagicMock()
        tess.get_languages.return_value = ["eng", "rus"]
        tess.image_to_string.return_value = "Иванов Иван Иванович +7 999 123-45-67"
        pil = MagicMock()
        pil.Image.open.return_value = object()
        fitz = MagicMock()
        with patch.dict("sys.modules", {"pytesseract": tess, "PIL": pil}):
            result = extract_pdf_pages([page], fitz)
        self.assertEqual(result["pages"][0]["text"], "Иванов Иван Иванович +7 999 123-45-67")
        self.assertTrue(result["pages"][0]["ocr"])
        self.assertEqual(result["ocr_pages"], 1)
        tess.image_to_string.assert_called_once()
        self.assertEqual(tess.image_to_string.call_args.kwargs["lang"], "rus+eng")

    def test_ocr_failure_is_reported_not_fatal(self):
        page = self._page("")
        tess = MagicMock()
        tess.get_languages.side_effect = FileNotFoundError("tesseract not found")
        pil = MagicMock()
        with patch.dict("sys.modules", {"pytesseract": tess, "PIL": pil}):
            result = extract_pdf_pages([page], MagicMock())
        self.assertEqual(result["ocr_failed"], 1)
        self.assertIn("Tesseract OCR", result["ocr_error"])

    def test_ocr_page_limit_is_enforced(self):
        pages = [self._page("") for _ in range(3)]
        tess = MagicMock()
        tess.get_languages.return_value = ["eng"]
        tess.image_to_string.return_value = "recognized"
        pil = MagicMock()
        pil.Image.open.return_value = object()
        with patch.dict("sys.modules", {"pytesseract": tess, "PIL": pil}):
            result = extract_pdf_pages(pages, MagicMock(), max_ocr_pages=2)
        self.assertEqual(result["ocr_attempted"], 2)
        self.assertEqual(result["ocr_skipped_limit"], 1)
        self.assertEqual(tess.image_to_string.call_count, 2)


if __name__ == "__main__":
    unittest.main()
