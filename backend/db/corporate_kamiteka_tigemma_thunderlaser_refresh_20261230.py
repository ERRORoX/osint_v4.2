"""TIGEMMA manufacturer identity and KAMITEKA catalogue status; Thunder Laser relationship refresh."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-tigemma-thunderlaser-refresh-20261230-v1"


def load_kamiteka_tigemma_thunderlaser_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    def item(name, entity_type, role, url, excerpt, confidence="high",
             verification="official_source", relationship="manufacturer_product_or_channel"):
        return {
            "name": name, "entity_type": entity_type, "role": role,
            "confidence": confidence, "verification_status": verification,
            "relationship_type": relationship, "url": url, "excerpt": excerpt
        }

    sources = [
        {
            "name": "Vanad — TIGEMMA manufacturer profile",
            "ok": True,
            "url": "https://vanad.sk/tigemma/",
            "results": [
                item(
                    "TIGEMMA spol. s r.o. — Czech manufacturer of industrial filtration and extraction systems",
                    "manufacturer_identity",
                    "Vanad's industrial-equipment page identifies TIGEMMA spol. s r.o. as a Czech company founded in 1995 and describes it as a manufacturer of filtration and extraction equipment. This independently supports TIGEMMA's manufacturer identity and product sector; it does not establish any commercial relationship with KAMITEKA.",
                    "https://vanad.sk/tigemma/",
                    "The page states: 'Česká spoločnosť TIGEMMA spol. s r.o. bola založená v roku 1995' and 'spoločnosť výrobcom filtračných a odsávacích zariadení'.",
                    "high", "independent_industry_company_profile", "manufacturer_identity"
                )
            ]
        },
        {
            "name": "TIGEMMA official website — TFD and TFS product families",
            "ok": True,
            "url": "https://www.tigemma.cz/",
            "results": [
                item(
                    "TIGEMMA — official TFD and TFS industrial filtration product families",
                    "manufacturer_product_catalogue",
                    "TIGEMMA's own domain publishes TFD and TFS filtration-unit product pages with model ranges and technical specifications. TFD is described for medium-load applications and TFS for heavy-duty/high-load applications. This corroborates the product identity and manufacturer's own technical descriptions.",
                    "https://www.tigemma.cz/filtracni-jednotky-tfd",
                    "Official TFD page lists TIG TFD 1250/19 through TIG TFD 4850/76 and technical data; official TFS page lists TIG TFS 3700/63 through TIG TFS 13400/224.",
                    "high", "manufacturer_official_product_pages", "manufacturer_product_line"
                )
            ]
        },
        {
            "name": "KAMITEKA official catalogue — TIGEMMA product listings",
            "ok": True,
            "url": "https://kamiteka.eu/products?category=pipe-fiber-laser",
            "results": [
                item(
                    "KAMITEKA — TIGEMMA TFD, TFS and TIGTOWER listed in its product catalogue",
                    "company_catalogue_brand_listing",
                    "KAMITEKA's official product catalogue lists three TIGEMMA product groups: TIGTOWER filter towers, TFS filtration units and TFD filtration units. Its individual product pages describe the equipment and specifications. This establishes catalogue/commercial offering presence only; no manufacturer-issued dealer appointment, territory, exclusivity or signed distribution agreement has been located.",
                    "https://kamiteka.eu/products?category=pipe-fiber-laser",
                    "The product catalogue lists 'Tigemma TIGTOWER filter towers', 'Tigemma TFS filtration units' and 'Tigemma TFD filtration units'. Individual KAMITEKA product pages: /filters/tigemma-tigtower-filter-towers, /filters/tigemma-tfs-filtration-units, /filters/tigemma-tfd-filtration-units.",
                    "high", "company_published_catalogue_listing_authorization_unverified", "catalogue_listing_distribution_unverified"
                )
            ]
        },
        {
            "name": "Thunder Laser Europe — official country contact directory",
            "ok": True,
            "url": "https://eu.thunderlaser.com/contact-us/",
            "results": [
                item(
                    "MB KAMITEKA — manufacturer-listed Thunder Laser sales/distribution contact for Lithuania",
                    "manufacturer_confirmed_country_representative",
                    "Thunder Laser Europe's official country contact directory lists MAZOJI BENDRIJA KAMITEKA under Lithuania, including address Vilties 11, phone +370 633 33382, info@kamiteka.eu, contact Ivan Savickij and VAT LT100010424212. This is direct manufacturer-domain evidence of a Lithuania-specific sales/distribution channel. The page does not disclose exclusivity, contract term, sales targets or any appointment covering Latvia, Estonia, Czechia or the wider Baltic region.",
                    "https://eu.thunderlaser.com/contact-us/",
                    "Lithuania — Company: MAZOJI BENDRIJA KAMITEKA; Phone: +370 633 33382; Email: info@kamiteka.eu; Contact Person: Ivan Savickij; VAT: LT100010424212.",
                    "high", "manufacturer_listed_country_contact", "manufacturer_listed_country_distributor"
                ),
                item(
                    "MB KAMITEKA — historical self-description as Thunder Laser distributor",
                    "company_self_published_distribution_claim",
                    "The MB Kamiteka YouTube channel description states that KAMITEKA was an official distributor of Thunder Laser and other brands in the Baltic region. This is a historical company-controlled self-claim and is weaker than a current manufacturer directory. The current Thunder Laser Europe page independently lists KAMITEKA specifically for Lithuania; neither source establishes exclusivity or a wider contractual territory.",
                    "https://www.youtube.com/channel/UCEbGLzU0zw86w2Sr7LEKRVw",
                    "Channel description: 'We are offcial distributor of Kimla, Volter, Lemans, Eckert, Thunderlaser and other brands in Baltic region'.",
                    "medium", "company_self_claim_historical_manufacturer_directory_confirms_lithuania_only", "historical_self_claimed_baltic_distribution"
                )
            ]
        },
        {
            "name": "KAMITEKA Czech website — Thunder Laser catalogue description",
            "ok": True,
            "url": "https://kamiteka.cz/",
            "results": [
                item(
                    "KAMITEKA CZ — Thunder Laser machines described in the Czech product offering",
                    "company_product_catalogue_listing",
                    "KAMITEKA's Czech website describes Thunder Laser as a producer of CO2 laser cutters and engravers and presents the equipment within its product offering. This supports a commercial catalogue relationship but does not independently establish a Czech manufacturer-appointed dealership; the current Thunder Laser Europe directory entry located in this research is Lithuania-specific.",
                    "https://kamiteka.cz/",
                    "The page states 'Thunder Laser is professionally engaged in producing laser cutter and laser engraver' and describes the machine applications.",
                    "high", "company_published_catalogue_listing", "catalogue_listing_distribution_unverified"
                )
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "TIGEMMA spol. s r.o.", "Thunder Laser"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners", "products_brands", "manufacturer_relationships"],
        "summary": {
            "research_scope": "TIGEMMA manufacturer identity and KAMITEKA catalogue status; Thunder Laser manufacturer-side country listing refresh",
            "checked_at": "2026-12-30",
            "classification": "TIGEMMA is independently identified as a Czech manufacturer of industrial filtration/extraction systems; KAMITEKA lists TFD, TFS and TIGTOWER products in its official catalogue, but formal KAMITEKA dealer authorization remains unverified. Thunder Laser Europe's official directory lists MB KAMITEKA as a Lithuania contact/distribution channel; no exclusivity or wider Baltic territory is evidenced. KAMITEKA's historical YouTube channel description self-claims Baltic distributor status, but the current manufacturer directory supports Lithuania specifically.",
            "verification_tasks": [
                "Ask TIGEMMA spol. s r.o. to confirm whether MB KAMITEKA is an appointed reseller/distributor, the territory, term and after-sales responsibilities.",
                "Search TIGEMMA's official dealer network or obtain a manufacturer-issued partner confirmation; do not promote catalogue listing to confirmed dealer status without it.",
                "Ask Thunder Laser Europe to confirm whether KAMITEKA's Lithuania listing is current, whether it is an authorized distributor or country contact, and whether any other territories are covered.",
                "Seek customer-side evidence of actual TIGEMMA and Thunder Laser installations sold or serviced by KAMITEKA."
            ]
        },
        "sources": sources,
        "findings": [item for source in sources for item in source["results"]],
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Verify TIGEMMA — KAMITEKA reseller/distributor appointment",
                "description": "Obtain written confirmation directly from TIGEMMA spol. s r.o. covering legal counterparty, territory, appointment type, term, exclusivity and service obligations. Current evidence confirms manufacturer identity and KAMITEKA catalogue listings only.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Clarify Thunder Laser — KAMITEKA territory and contractual status",
                "description": "Request manufacturer confirmation of the current Lithuania listing, legal status (distributor, reseller or contact), contract term, exclusivity and any additional territories. Do not infer Baltic-wide rights from the older KAMITEKA self-description.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Find customer-side TIGEMMA and Thunder Laser installation evidence",
                "description": "Identify named customer sites and obtain independent customer announcements, acceptance records, serial-number references or other transaction-level evidence.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
