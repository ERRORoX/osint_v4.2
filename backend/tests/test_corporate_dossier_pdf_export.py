import unittest

from pypdf import PdfReader
from io import BytesIO

from backend.db.corporate_pdf_export import build_corporate_dossier_pdf, build_kamiteka_executive_pdf


class CorporateDossierPdfExportTests(unittest.TestCase):
    def test_builds_pdf_with_findings_evidence_sources_and_history(self):
        dossier = {
            "id": "a" * 24,
            "canonical_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "legal_name": "MB KAMITEKA",
            "registration_number": "304256548",
            "jurisdiction": "LT",
            "website": "https://kamiteka.eu/",
            "aliases": ["KAMITEKA", "MB KAMITEKA"],
            "counts": {"runs": 1, "findings": 1, "evidence": 1, "manual_tasks": 1},
            "profile": {"legal_name": "MB KAMITEKA"},
            "methodology": "Проверка партнёрской сети и открытых источников.",
            "findings": [{
                "name": "Thunder Laser",
                "entity_type": "partner_brand",
                "role": "Manufacturer-listed Lithuania contact.",
                "confidence": "high",
                "verification_status": "manufacturer_country_contact_listing",
                "evidence": [{
                    "source_name": "Thunder Laser Europe",
                    "source_url": "https://eu.thunderlaser.com/contact-us/",
                    "evidence_text": "The manufacturer lists MB KAMITEKA as Lithuania contact.",
                    "captured_at": "2026-12-30T00:00:00+00:00",
                    "verification_basis": "manufacturer",
                    "relationship_type": "manufacturer_listed_lithuania_sales_contact",
                }],
            }],
            "source_catalog": [{
                "run_id": "kamiteka-test-run",
                "name": "Official manufacturer source",
                "ok": True,
                "results": [{
                    "title": "Thunder Laser contact directory",
                    "url": "https://eu.thunderlaser.com/contact-us/",
                    "excerpt": "Lithuania — MB KAMITEKA",
                }],
            }],
            "runs": [{
                "run_id": "kamiteka-test-run",
                "query": "MB KAMITEKA partner network",
                "status": "completed",
                "completed_at": "2026-12-30T00:00:00+00:00",
                "summary": {"research_scope": "partners"},
            }],
            "manual_tasks": [{
                "title": "Check current authorization",
                "task_type": "partners",
                "status": "open",
                "instructions": "Check current manufacturer dealer locator.",
                "queries": ['"MB KAMITEKA" authorized distributor'],
            }],
        }
        pdf = build_corporate_dossier_pdf(dossier)
        payload = pdf.getvalue()
        self.assertTrue(payload.startswith(b"%PDF-"))
        self.assertGreater(len(payload), 1500)
        extracted = "\\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(payload)).pages)
        self.assertIn("Проверка партнёрской сети", extracted)
        self.assertIn("Доказательство", extracted)
        self.assertIn("Thunder Laser", extracted)


    def test_kamiteka_executive_report_is_compact_and_contains_graph_and_sources(self):
        dossier = {
            "id": "b" * 24, "brand_name": "KAMITEKA", "canonical_name": "MB KAMITEKA",
            "legal_name": "MB KAMITEKA", "counts": {"runs": 2, "findings": 1, "evidence": 1},
            "findings": [{
                "name": "Thunder Laser", "entity_type": "partner_brand",
                "role": "KAMITEKA is listed by the manufacturer as the Lithuania contact.",
                "confidence": "high", "verification_status": "manufacturer_country_contact_listing",
                "evidence": [{
                    "source_name": "Thunder Laser Europe",
                    "source_url": "https://eu.thunderlaser.com/contact-us/",
                    "evidence_text": "The manufacturer lists MB KAMITEKA as Lithuania contact.",
                    "captured_at": "2026-12-30", "verification_basis": "manufacturer",
                    "relationship_type": "manufacturer_listed_lithuania_sales_contact"
                }]
            }]
        }
        pdf = build_kamiteka_executive_pdf(dossier).getvalue()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        extracted = "\\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf)).pages)
        self.assertIn("КРАТКИЙ ВЫВОД", extracted)
        self.assertIn("Thunder Laser", extracted)
        self.assertIn("Первоисточник", extracted)
        self.assertIn("ГРАФ ПАРТНЁРСКИХ ЗАЯВЛЕНИЙ", extracted)
        self.assertNotIn("Corporate Partner Intelligence Report", extracted)
        self.assertNotIn("Confidence:", extracted)
        self.assertNotIn("Evidence:", extracted)
        self.assertNotIn("UTC", extracted)


    def test_kamiteka_report_is_strictly_scoped_and_deduplicates_partner_brands(self):
        findings = []
        for name in [
            "Thunder Laser", "Thunder Laser manufacturer contact duplicate",
            "TIGEMMA", "TIGEMMA TFD catalogue duplicate",
            "Özgenç Makina", "Özgenç Makina OMRM 113 project",
            "KIMLA", "KIMLA BPF project duplicate",
            "LeMans", "SMC", "Schneider", "Raytools", "Other manufacturers"
        ]:
            findings.append({
                "name": name, "entity_type": "partner_brand", "confidence": "high",
                "verification_status": "manufacturer_confirmation",
                "role": "fixture",
                "evidence": [{
                    "source_name": "fixture",
                    "source_url": "https://example.test/",
                    "evidence_text": "fixture",
                    "verification_basis": "manufacturer",
                    "relationship_type": "fixture"
                }]
            })
        dossier = {
            "id": "c" * 24, "brand_name": "KAMITEKA", "canonical_name": "MB KAMITEKA",
            "legal_name": "MB KAMITEKA", "findings": findings,
            "counts": {"runs": 99, "findings": len(findings), "evidence": 99}
        }
        pdf = build_kamiteka_executive_pdf(dossier).getvalue()
        extracted = "\\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf)).pages)
        self.assertIn("Thunder Laser", extracted)
        self.assertIn("TIGEMMA", extracted)
        self.assertIn("Özgenç Makina", extracted)
        self.assertIn("KIMLA", extracted)
        self.assertIn("собственная марка", extracted.lower())
        self.assertNotIn("SMC", extracted)
        self.assertNotIn("Schneider", extracted)
        self.assertNotIn("Raytools", extracted)
        self.assertNotIn("Other manufacturers", extracted)
        self.assertNotIn("99 нормализованных", extracted)
        self.assertNotIn("manufacturer_confirmation", extracted)
        self.assertNotIn("fixture", extracted)
        self.assertNotIn("Corporate Partner Intelligence Report", extracted)



if __name__ == "__main__":
    unittest.main()
