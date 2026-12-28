"""Manufacturer-side distribution and service evidence supplement for MB KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-manufacturer-side-confirmation-20261228-v1"


def load_kamiteka_manufacturer_side_confirmation():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    def item(name, entity_type, role, url, excerpt, confidence="high",
             verification="manufacturer_published_record", relationship="manufacturer_distribution"):
        return {
            "name": name, "entity_type": entity_type, "role": role,
            "confidence": confidence, "verification_status": verification,
            "relationship_type": relationship, "url": url, "excerpt": excerpt
        }

    sources = [
        {
            "name": "Thunder Laser Europe — official country contact/distributor directory",
            "ok": True, "url": "https://eu.thunderlaser.com/contact-us/",
            "results": [
                item(
                    "MB KAMITEKA — Thunder Laser representative/distributor in Lithuania",
                    "manufacturer_confirmed_distributor",
                    "Thunder Laser Europe's official contact page lists MAZOJI BENDRIJA KAMITEKA under Lithuania, with Ivan Savickij as contact person, KAMITEKA's telephone and email, and VAT LT100010424212. This is manufacturer-side evidence of a country-level Thunder Laser sales/distribution relationship. The page does not specify exclusivity, contract term, or whether the territory extends beyond Lithuania.",
                    "https://eu.thunderlaser.com/contact-us/",
                    "Lithuania — Company: MAZOJI BENDRIJA KAMITEKA; Phone: +370 633 33382; Email: info@kamiteka.eu; Contact Person: Ivan Savickij; VAT: LT100010424212.",
                    "high", "manufacturer_listed", "manufacturer_listed_country_distributor"
                )
            ]
        },
        {
            "name": "KAMITEKA official service subdomain — EXCITECH service offer",
            "ok": True, "url": "https://excitech.kamiteka.eu/services",
            "results": [
                item(
                    "KAMITEKA — CNC installation, training, repair and Baltic after-sales service",
                    "company_service_capability_claim",
                    "The EXCITECH-branded KAMITEKA subdomain describes KAMITEKA services including CNC installation, training, maintenance, repair, parts delivery, software maintenance and machine transportation/reassembly, and claims service throughout the Baltic States. This confirms a published service offer on a KAMITEKA-controlled web property; it does not establish manufacturer authorization by EXCITECH or prove that every listed service was performed for an EXCITECH machine.",
                    "https://excitech.kamiteka.eu/services",
                    "The page lists installation, training, service, repair, parts delivery, software maintenance and transportation; it states 'Service throughout the Baltic States' and gives KAMITEKA contact details.",
                    "high", "company_published_service_claim", "regional_cnc_after_sales_service"
                )
            ]
        },
        {
            "name": "KAMITEKA official Lithuanian-language contacts — Baltic sales coverage",
            "ok": True, "url": "https://kamiteka.eu/lt/kontaktai",
            "results": [
                item(
                    "KAMITEKA — country-assigned sales contacts for Latvia, Lithuania and Estonia",
                    "regional_sales_coverage",
                    "KAMITEKA's official contacts page assigns sales contacts to Latvia, Lithuania and Estonia. This supports an organized Baltic sales coverage model, but the country-assigned representatives do not by themselves prove registered branches, subsidiaries or physical offices in each country.",
                    "https://kamiteka.eu/lt/kontaktai",
                    "The page lists country sales managers under Latvia (Viktors, Janis), Lithuania (Andžej, Gintas, Algis, Igor) and Estonia (Ivan), with contact details.",
                    "high", "company_published_regional_contact_directory", "regional_sales_coverage"
                )
            ]
        },
        {
            "name": "KAMITEKA official Russian homepage — historical 2022 operating claims",
            "ok": True, "url": "https://kamiteka.eu/ru",
            "results": [
                item(
                    "KAMITEKA — 78 CNC machines sold in 2022 and €4,580,200 turnover claim",
                    "historical_company_performance_claim",
                    "KAMITEKA's homepage reports 78 CNC machines sold during 2022 and annual turnover of €4,580,200. These are historical company-published claims; they are not audited financial statements and should not be mixed with 2025 financial-provider data.",
                    "https://kamiteka.eu/ru",
                    "The homepage displays '78' CNC machines sold during 2022 and '4 580 200' annual turnover for 2022.",
                    "medium", "company_published_historical_metric", "historical_sales_and_turnover_claim"
                )
            ]
        },
        {
            "name": "Manufacturer official channels checked — dealer status not established in this pass",
            "ok": True, "url": "https://www.kimla-cnc.com/contact",
            "results": [
                item(
                    "KIMLA — manufacturer contact channel; KAMITEKA authorization not independently established",
                    "manufacturer_relationship_verification_gap",
                    "KIMLA's official contact page provides international machine-sales, technical support, service and logistics contacts, but the reviewed page does not identify KAMITEKA as a dealer. KAMITEKA catalogue presence remains confirmed separately; authorized or exclusive dealer status remains unverified.",
                    "https://www.kimla-cnc.com/contact",
                    "The manufacturer page lists international machine sales and dedicated service/logistics contacts; no KAMITEKA entry appears in the reviewed page content.",
                    "medium", "manufacturer_page_reviewed_no_match", "dealer_authorization_unverified"
                ),
                item(
                    "Özgenç Makina — official dealer locator available; KAMITEKA match not established",
                    "manufacturer_relationship_verification_gap",
                    "Özgenç's official contact page includes an 'Our Dealers' locator, but the accessible page content reviewed in this pass does not expose a country-by-country text list sufficient to verify a KAMITEKA listing. KAMITEKA's product catalogue listing remains a separate fact; authorization is unresolved.",
                    "https://ozgencmachine.com/contact",
                    "The official page identifies Özgenç Makina and an 'Our Dealers' map/locator. The accessible text does not establish a KAMITEKA listing.",
                    "medium", "manufacturer_locator_review_inconclusive", "dealer_authorization_unverified"
                )
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "MAZOJI BENDRIJA KAMITEKA"],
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
        "selected_categories": ["partners", "products_brands", "projects", "digital_presence", "reputation"],
        "summary": {
            "research_scope": "manufacturer_side_distribution_verification_baltic_service_and_historical_metrics",
            "checked_at": "2026-12-28",
            "key_result": "Thunder Laser Europe's official country directory lists MB KAMITEKA as its Lithuania representative/distributor. This is the strongest manufacturer-side partner confirmation found in this pass.",
            "classification": "Thunder Laser is manufacturer-listed for Lithuania. EXCITECH subdomain content supports a KAMITEKA-published service offer but not EXCITECH authorization. Country-assigned contacts support regional Baltic sales coverage, not registered foreign branches. KIMLA and Özgenç authorization remains unresolved.",
            "not_confirmed": [
                "Thunder Laser exclusivity or contractual validity period",
                "EXCITECH authorized distributor or service-centre status",
                "KAMITEKA registered branches in Latvia or Estonia",
                "KIMLA authorized-dealer status",
                "Özgenç authorized-dealer status",
                "2022 homepage turnover and machine-sales claims as audited figures"
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
