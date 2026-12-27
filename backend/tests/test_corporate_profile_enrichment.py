import unittest
from unittest.mock import patch

from modules.corporate_intelligence.profile_enrichment import enrich_company_profile


class CorporateProfileEnrichmentTests(unittest.TestCase):
    @patch("modules.corporate_intelligence.profile_enrichment._opencorporates_candidate")
    @patch("modules.corporate_intelligence.profile_enrichment._gleif_candidate")
    @patch("modules.corporate_intelligence.profile_enrichment._fetch_website")
    def test_existing_values_are_not_overwritten(self, website, gleif, opencorporates):
        website.return_value = (
            {"brand_name": "Example", "description": "Published description"},
            "https://example.org/"
        )
        gleif.return_value = ({
            "name": "GLEIF", "url": "https://search.gleif.org/record/123",
            "excerpt": "Exact registry record", "status": "global_lei_registry",
            "fields": {"legal_name": "Example GmbH", "registration_number": "NEW-123"}
        }, None)
        opencorporates.return_value = (None, "API token not configured")
        result = enrich_company_profile(
            "Example GmbH",
            identity={"legal_name": "Example GmbH", "registration_number": "OLD-123"},
            website="https://example.org/"
        )
        self.assertEqual(result["identity"]["registration_number"], "OLD-123")
        self.assertEqual(result["identity"]["description"], "Published description")
        self.assertIn("registration_number", result["identity"]["field_evidence"])
        self.assertTrue(result["identity"]["field_evidence"]["registration_number"][0]["conflicts_with_existing"])

    @patch("modules.corporate_intelligence.profile_enrichment._opencorporates_candidate", return_value=(None, "No token"))
    @patch("modules.corporate_intelligence.profile_enrichment._gleif_candidate", return_value=(None, "No exact match"))
    def test_unavailable_sources_do_not_invent_profile_values(self, _gleif, _oc):
        result = enrich_company_profile("Unlisted Example Ltd", identity={})
        self.assertEqual(result["identity"].get("registration_number"), None)
        self.assertEqual(result["sources"], [])
        self.assertEqual(len(result["errors"]), 2)

    def test_empty_company_name_is_rejected(self):
        with self.assertRaises(ValueError):
            enrich_company_profile("")


if __name__ == "__main__":
    unittest.main()
