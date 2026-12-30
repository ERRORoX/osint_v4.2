"""Persist manufacturer-side Transfluid channel mapping and KAMITEKA commercial lead."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_transfluid_official_sales_network_crosscheck_20261230-v1"


def load_kamiteka_transfluid_official_sales_network_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Tapimer Oy — Transfluid distributor covering Lithuania",
            "entity_type": "company",
            "role": (
                "Transfluid's official European sales-network page lists Tapimer Oy under "
                "Distributors for Industrial and Marine products and explicitly assigns the "
                "territory Estonia, Finland, Latvia and Lithuania. This is manufacturer-side "
                "confirmation of Tapimer's listed distributor role and territory. The source "
                "does not state exclusivity."
            ),
            "confidence": "high",
            "verification_status": "manufacturer_official_sales_network_confirmed",
            "relationship_type": "official_distributor",
            "url": "https://www.transfluid.eu/en/sales-network/",
            "excerpt": "Tapimer Oy — Industrial, Marine — Estonia, Finland, Latvia, Lithuania — motor@tapimer.fi — https://www.tapimer.fi/",
        },
        {
            "name": "KAMITEKA — commercial Transfluid product offering; appointment unverified",
            "entity_type": "company",
            "role": (
                "KAMITEKA's own website markets multiple Transfluid machine product pages, "
                "including T Cut and T Form models, and the TECH INDUSTRY 2025 exhibitor "
                "catalogue lists Transfluid among KAMITEKA's trademarks. These are evidence "
                "of a commercial/product portfolio association, not independent proof of "
                "authorized dealership, territory, exclusivity or current appointment. "
                "Transfluid's public sales-network listing identifies Tapimer Oy for Lithuania; "
                "this creates a regional channel-overlap lead requiring clarification, not a "
                "proven conflict or proof that KAMITEKA lacks a separate arrangement."
            ),
            "confidence": "medium",
            "verification_status": "commercial_presence_self_published_and_trade_catalogue; manufacturer_appointment_unverified",
            "relationship_type": "commercial_product_portfolio_channel_overlap_candidate",
            "url": "https://kamiteka.eu/pipe-processing-machines/transfluid-t-cut",
            "excerpt": "KAMITEKA product page markets Transfluid T Cut machines and provides KAMITEKA sales contact. TECH INDUSTRY 2025 catalogue lists Transfluid as a KAMITEKA trademark: https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
        },
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Transfluid", "Tapimer Oy"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["official_distributors", "commercial_relationships", "regional_channel_overlap"],
        "summary": {
            "research_scope": "Manufacturer-side verification of Transfluid's Baltic distributor channel and KAMITEKA's Transfluid commercial portfolio.",
            "checked_at": "2026-12-30",
            "key_result": "Transfluid's official sales network lists Tapimer Oy as Industrial/Marine distributor for Estonia, Finland, Latvia and Lithuania. KAMITEKA markets Transfluid equipment and lists the brand in TECH INDUSTRY 2025, but its appointment by Transfluid is not independently confirmed.",
            "competitive_relevance": "Tapimer is a confirmed official channel in Lithuania and therefore a regional channel-overlap lead for KAMITEKA's Transfluid portfolio. No exclusivity or direct conflict is established.",
            "verification_needed": "Ask Transfluid to confirm whether KAMITEKA is an authorized reseller, subdealer, integrator or independent reseller; define territory, industrial vs marine product scope, appointment dates, and whether Tapimer's territory is exclusive.",
            "sources_and_limitations": "Manufacturer sales network is primary evidence for Tapimer. KAMITEKA website is self-published; TECH INDUSTRY 2025 is an exhibitor catalogue. Neither independently confirms KAMITEKA's authorization.",
            "deduplication_instruction": "This Transfluid official sales-network cross-check is completed; do not repeat unless the manufacturer publishes a changed directory or new primary-source evidence appears."
        },
        "sources": [
            {
                "name": "Transfluid official European sales network",
                "ok": True,
                "url": "https://www.transfluid.eu/en/sales-network/",
                "results": [findings[0]]
            },
            {
                "name": "KAMITEKA Transfluid T Cut product page",
                "ok": True,
                "url": "https://kamiteka.eu/pipe-processing-machines/transfluid-t-cut",
                "results": [findings[1]]
            },
            {
                "name": "TECH INDUSTRY 2025 exhibitor catalogue — KAMITEKA",
                "ok": True,
                "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                "results": [findings[1]]
            },
            {
                "name": "Transfluid official Sales Germany and Europe",
                "ok": True,
                "url": "https://www.transfluid.net/the-company/sales/sales-germany-and-europe",
                "results": [{
                    "name": "Transfluid publishes regional Area Sales Manager coverage",
                    "entity_type": "manufacturer_contact_structure",
                    "role": "Official page lists an Area Sales Manager for Germany (East) and Eastern Europe, and another for Germany (North) and Northern Europe. It provides a route for manufacturer-side confirmation; it does not name KAMITEKA.",
                    "confidence": "high",
                    "verification_status": "manufacturer_official_sales_contact_page",
                    "relationship_type": "manufacturer_sales_contact_structure",
                    "url": "https://www.transfluid.net/the-company/sales/sales-germany-and-europe",
                    "excerpt": "Area Sales Manager — Germany (East) & Eastern Europe; Area Sales Manager — Germany (North) & Northern Europe."
                }]
            }
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Obtain Transfluid confirmation of KAMITEKA appointment and Baltic territory",
                "description": "Use Transfluid's official sales network and regional sales contact channel to verify KAMITEKA's exact status (authorized distributor, subdealer, integrator or independent reseller), product segment (industrial/marine), territory, exclusivity and validity dates. Also clarify how this relates to Tapimer Oy's listed Estonia/Finland/Latvia/Lithuania territory.",
                "priority": "high",
                "status": "open"
            }
        ]
    }
    return save_research_report(report)
