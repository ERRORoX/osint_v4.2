"""VOLTER manufacturer-side cross-check and refreshed MB KAMITEKA registry metrics."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-volter-address-registry-refresh-20261230-v1"


def load_kamiteka_volter_address_registry_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "VOLTER official manufacturer website — company identity, dealer network and factory address",
            "ok": True,
            "url": "https://volter.com/about",
            "results": [
                {
                    "name": "VOLTER — Czech CNC router manufacturer and authorized dealer network",
                    "entity_type": "manufacturer_identity_and_distribution_network",
                    "role": "VOLTER's official About page describes VOLTER as a Czech manufacturer of large-format professional 3-axis CNC routers and states that its global network includes more than 15 authorized dealerships. The reviewed page does not name KAMITEKA, so it confirms the manufacturer's identity and existence of a dealer network but does not independently confirm KAMITEKA's dealer status.",
                    "confidence": "high",
                    "verification_status": "manufacturer_official_company_statement",
                    "relationship_type": "manufacturer_identity_and_dealer_network_context",
                    "url": "https://volter.com/about",
                    "excerpt": "VOLTER describes itself as a Czech manufacturer of large-format professional 3-axis CNC routers and states that its global presence includes a network of over 15 authorized dealerships."
                },
                {
                    "name": "VOLTER factory address — Zengrova 131, Kolín IV",
                    "entity_type": "manufacturer_factory_location",
                    "role": "VOLTER's official contact page lists its factory at Zengrova 131, 280 02 Kolín IV, Czech Republic. KAMITEKA CZ's About page separately identifies Zengrova 131 as its address/showroom. This is an exact address overlap and a significant due-diligence lead for a shared premises, showroom, or operational relationship; it does not by itself prove common ownership, corporate control, or that KAMITEKA manufactures VOLTER machines.",
                    "confidence": "high",
                    "verification_status": "both_parties_official_websites_address_match",
                    "relationship_type": "shared_business_address_candidate",
                    "url": "https://volter.com/contact",
                    "excerpt": "VOLTER official contact page: FACTORY ADDRESS — Zengrova 131, 280 02 Kolín IV, Czech Republic. KAMITEKA CZ About page lists 'Our address: Zengrova 131, 280 02 Kolín IV'."
                }
            ]
        },
        {
            "name": "MB KAMITEKA registry-derived financial and workforce refresh",
            "ok": True,
            "url": "https://www.topimones.lt/registras/mb-kamiteka",
            "results": [
                {
                    "name": "MB KAMITEKA — refreshed 2025 financials and 29 December 2026 SODRA headcount",
                    "entity_type": "company_financial_and_workforce_metrics",
                    "role": "The registry-data profile retrieved 29 December 2026 reports 2025 revenue of EUR 3,129,638 versus EUR 3,341,371 in 2024 (-6.3%), net loss of EUR 104,347, and 16 insured employees as of 29 December 2026 based on SODRA daily data. These are registry-derived/aggregated figures, not an audit opinion. Earlier provider snapshots showed 13 employees, so headcount should retain its source/date context.",
                    "confidence": "high",
                    "verification_status": "registry_derived_data_provider_snapshot",
                    "relationship_type": "financial_performance_and_workforce_metrics",
                    "url": "https://www.topimones.lt/registras/mb-kamiteka",
                    "excerpt": "TopĮmonės profile, retrieved 2026-12-29: 2025 revenue EUR 3,129,638; 2024 revenue EUR 3,341,371; change -6.3%; net profit/loss -EUR 104,347; SODRA insured employees 16 as of 2026-12-29."
                }
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "VOLTER", "VOLTER TECH"],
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
        "selected_categories": ["partners", "digital_presence", "reputation"],
        "summary": {
            "research_scope": "volter_manufacturer_crosscheck_shared_address_candidate_and_registry_metrics_refresh",
            "checked_at": "2026-12-30",
            "classification": "VOLTER's official site confirms the Czech manufacturer identity, a dealer network of 15+ authorized dealerships, and factory address Zengrova 131, Kolín IV. KAMITEKA CZ's official About page independently lists the same address. This is a high-confidence address-match lead, not proof of ownership, control, or a formal distribution contract. The official VOLTER page reviewed does not name KAMITEKA as a dealer.",
            "metrics_caveats": "Latest provider snapshot retrieved 2026-12-29 reports 2025 revenue EUR 3,129,638 (-6.3% year-on-year), net loss EUR 104,347 and 16 SODRA-insured employees on 2026-12-29. Employee counts differ across providers and snapshots; always retain date and source.",
            "verification_tasks": [
                "Obtain official VOLTER confirmation whether KAMITEKA CZ s.r.o. or MB KAMITEKA is an authorized dealer, and identify territory, validity dates and legal contracting party.",
                "Verify whether VOLTER and KAMITEKA CZ occupy the same premises at Zengrova 131, and whether the site is a shared showroom, factory, registered office or separate units.",
                "Obtain Czech company-register and property/lease evidence before inferring common ownership or operational control."
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
