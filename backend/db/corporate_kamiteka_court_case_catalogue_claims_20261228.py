"""Court judgment, catalogue breadth and company-published distributor claims for MB KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_court_case_catalogue_claims_20261228_v1"


def load_kamiteka_court_case_catalogue_claims():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "Lithuanian Court Information System — Vilnius Regional Court appellate ruling e2A-26-936/2024",
            "ok": True,
            "url": "https://liteko.teismai.lt/viesasprendimupaieska/tekstas.aspx?id=bc71693d-3fd0-447b-9671-5e01635c1f80",
            "results": [
                {
                    "name": "MB KAMITEKA — adverse civil judgment concerning Thunder Laser NOVA51-130 sale",
                    "entity_type": "civil_litigation_case",
                    "role": "In civil case e2A-26-936/2024, the Vilnius Regional Court on 2024-01-11 dismissed MB KAMITEKA's appeal and left the first-instance judgment substantially unchanged. The dispute concerned a 2021 sale of a Thunder Laser NOVA51-130 machine for €10,150 to IĮ Laukinis ragas. The courts found the replacement machine continued to operate improperly, that defects were material and not remedied despite repeated service attempts, and that KAMITEKA had not proved the defects resulted from buyer misuse. The sale contract was terminated; the buyer was ordered to return the machine to KAMITEKA in restitution.",
                    "confidence": "high",
                    "verification_status": "official_court_record",
                    "relationship_type": "civil_product_quality_dispute",
                    "url": "https://liteko.teismai.lt/viesasprendimupaieska/tekstas.aspx?id=bc71693d-3fd0-447b-9671-5e01635c1f80",
                    "excerpt": "Court record identifies MB Kamiteka (code 304256548) as defendant and IĮ Laukinis ragas as claimant. It records termination of the 2021-04-07 Thunder Laser NOVA51-130 sale, refund of €10,150, 6% annual interest, €1,170.84 first-instance litigation costs and €800 appeal costs; the machine serial no. 2122588-5 is to be returned to KAMITEKA. Appellate court upheld the first-instance outcome on 2024-01-11."
                },
                {
                    "name": "Thunder Laser NOVA51-130 dispute — repeated service attempts and unresolved defects",
                    "entity_type": "after_sales_service_dispute",
                    "role": "The court judgment records multiple KAMITEKA service visits, replacement of components and remote adjustments, but concludes the second machine still did not function properly and the essential defects were not remedied. This is a documented individual dispute and should not be generalized into a claim of systemic product failure.",
                    "confidence": "high",
                    "verification_status": "official_court_record",
                    "relationship_type": "warranty_and_after_sales_dispute",
                    "url": "https://liteko.teismai.lt/viesasprendimupaieska/tekstas.aspx?id=bc71693d-3fd0-447b-9671-5e01635c1f80",
                    "excerpt": "The appellate ruling states that despite repeated repair attempts, parts replacement and remote adjustment, the machine's proper operation was not restored; it also records that KAMITEKA did not prove buyer misuse caused the defects."
                },
                {
                    "name": "Thunder Laser — product sale by MB KAMITEKA to Lithuanian business customer",
                    "entity_type": "documented_customer_transaction",
                    "role": "The court record establishes that MB KAMITEKA sold a Thunder Laser NOVA51-130 machine to IĮ Laukinis ragas under a purchase agreement dated 2021-04-07 for €10,150. This independently documents a real commercial transaction involving the brand, beyond catalogue presence.",
                    "confidence": "high",
                    "verification_status": "official_court_record",
                    "relationship_type": "documented_resale_transaction",
                    "url": "https://liteko.teismai.lt/viesasprendimupaieska/tekstas.aspx?id=bc71693d-3fd0-447b-9671-5e01635c1f80",
                    "excerpt": "The appellate court found that IĮ Laukinis ragas purchased the Thunder Laser NOVA51-130 from MB KAMITEKA on 2021-04-07 for €10,150."
                }
            ]
        },
        {
            "name": "KAMITEKA official product catalogue — 182 products, 24 categories and brand index",
            "ok": True,
            "url": "https://kamiteka.eu/products?category=cnc-routers",
            "results": [
                {
                    "name": "KAMITEKA — 182 product listings across 24 machinery categories",
                    "entity_type": "company_product_portfolio_metric",
                    "role": "KAMITEKA's official product catalogue displays 182 machines in 24 categories and lists brands including LeMans, KIMLA, Volter, IECHO, Hwacheon, Eckert, ABB, Transfluid, Kayakocvib, Özgenç Makina, Thunder Laser and TIGEMMA. This is a current catalogue snapshot, not a count of unique manufacturers, authorized partnerships, units sold or active customer installations.",
                    "confidence": "high",
                    "verification_status": "official_company_catalogue",
                    "relationship_type": "product_portfolio_scope",
                    "url": "https://kamiteka.eu/products?category=cnc-routers",
                    "excerpt": "The page states '182 machines in 24 categories' and shows brand filters including LeMans, KIMLA, Volter, IECHO, Hwacheon, Eckert, ABB, Transfluid, Kayakocvib, Ozgenc Makina, Thunder Laser and Tigemma."
                },
                {
                    "name": "Eckert — listed brand in KAMITEKA's official product catalogue",
                    "entity_type": "manufacturer_brand_in_catalogue",
                    "role": "Eckert appears in KAMITEKA's official catalogue brand filters with three product listings. This confirms catalogue representation; it does not prove that KAMITEKA is an authorized Eckert distributor or identify the territory/contract terms.",
                    "confidence": "high",
                    "verification_status": "official_catalog_listing",
                    "relationship_type": "catalogue_brand_listing",
                    "url": "https://kamiteka.eu/products?category=cnc-routers",
                    "excerpt": "The catalogue brand filter shows Eckert with 3 products."
                }
            ]
        },
        {
            "name": "MB KAMITEKA official YouTube channel — historical self-description",
            "ok": True,
            "url": "https://www.youtube.com/@mbkamiteka9803",
            "results": [
                {
                    "name": "KAMITEKA — historical claim of official distribution for KIMLA, VOLTER, LeMans, Eckert and Thunder Laser",
                    "entity_type": "company_published_distributor_claim",
                    "role": "The MB Kamiteka YouTube channel description states that the company was an official distributor of KIMLA, VOLTER, LeMans, Eckert and Thunder Laser in the Baltic region. The description also contains historical sales and ranking claims. This is a company-controlled self-description, not manufacturer-side confirmation; no date or validity period is specified, so treat it as a historical/undated claim requiring direct confirmation from each manufacturer.",
                    "confidence": "medium",
                    "verification_status": "company_statement_only",
                    "relationship_type": "self_declared_regional_distributor_status",
                    "url": "https://www.youtube.com/@mbkamiteka9803",
                    "excerpt": "The channel description says: 'We are official distributor of Kimla, Volter, Lemans, Eckert, Thunderlaser and other brands in Baltic region.'"
                }
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "MAŽOJI BENDRIJA KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "research",
        "selected_categories": ["partners", "products_brands", "projects", "reputation", "legal"],
        "summary": {
            "research_scope": "official_court_litigation_catalogue_breadth_and_company_distributor_claims",
            "checked_at": "2026-12-28",
            "key_findings": [
                "An official Lithuanian appellate court ruling dated 2024-01-11 upheld termination of a Thunder Laser NOVA51-130 sale contract between MB KAMITEKA and IĮ Laukinis ragas; €10,150 purchase price refund and costs were ordered, with the machine returned to KAMITEKA.",
                "KAMITEKA's official catalogue displays 182 machines in 24 categories and includes Eckert with three product listings.",
                "KAMITEKA's own YouTube channel description makes an undated historical claim of official Baltic distribution for KIMLA, VOLTER, LeMans, Eckert and Thunder Laser; manufacturer-side confirmation is still required brand by brand."
            ],
            "risk_treatment": "Record the court dispute as a substantiated individual civil product-quality and after-sales dispute. Do not extrapolate it into a systemic defect, fraud or criminality claim. The court judgment concerns a particular machine, customer and transaction.",
            "not_confirmed": [
                "Systemic quality failure across KAMITEKA product sales",
                "Current validity or exclusivity of the self-declared distribution relationships for KIMLA, VOLTER, LeMans and Eckert",
                "Manufacturer authorization for all brands in the 182-product catalogue"
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
