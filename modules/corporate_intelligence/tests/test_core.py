import unittest
from modules.corporate_intelligence.core.normalization import company_name_variants, normalize_domain
from modules.corporate_intelligence.core.scoring import score_finding
from modules.corporate_intelligence.discovery.relationship_classifier import classify_relationship
from modules.corporate_intelligence.graph.mapper import finding_to_graph

class CorporateIntelligenceTests(unittest.TestCase):
    def test_company_variants(self):
        self.assertEqual(company_name_variants("MB KAMITEKA"), ["MB KAMITEKA", "KAMITEKA"])
    def test_domain_normalization(self):
        self.assertEqual(normalize_domain("https://www.Example.eu/path"), "example.eu")
    def test_scoring_is_bounded(self):
        score, reasons = score_finding(source_class="official_registry", has_primary_url=True, has_excerpt=True)
        self.assertGreater(score, 0)
        self.assertLessEqual(score, 0.95)
        self.assertTrue(reasons)
    def test_ambiguous_relationship_is_mention(self):
        role, _ = classify_relationship("KAMITEKA was mentioned at an industry event")
        self.assertEqual(role, "mention")
    def test_graph_source_url_only_becomes_domain(self):
        payload = finding_to_graph("Example Ltd", {"url": "https://example.org/news", "source": "News"})
        self.assertEqual(payload["nodes"][0]["type"], "domain")

if __name__ == "__main__":
    unittest.main()
