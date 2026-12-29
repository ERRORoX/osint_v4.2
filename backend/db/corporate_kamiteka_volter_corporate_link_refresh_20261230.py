"""Registry-derived corporate-link refresh: KAMITEKA CZ and VOLTER Tech."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-volter-corporate-link-refresh-20261230-v1"


def load_kamiteka_volter_corporate_link_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "Czech company-register-derived profile — KAMITEKA CZ s.r.o. ownership history",
            "ok": True,
            "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
            "results": [
                {
                    "name": "KAMITEKA CZ s.r.o. — Ivan Savickij recorded as 100% shareholder and sole jednatel from 24 June 2024",
                    "entity_type": "czech_legal_entity_ownership_and_management",
                    "role": "The company-register-derived profile for KAMITEKA CZ s.r.o. (IČO 08578508, file C 321333) reports Ivan Savickij as the sole shareholder (100%) and sole managing director from 24 June 2024. The same profile records earlier shareholders Boris Pogorelskii, Sergey Novikov and Alexej Bobkov, with their interests ending on 24 June 2024. This is a third-party presentation of Czech register data; obtain a current official justice.cz extract and filed notarial documents before relying on it for legal proceedings.",
                    "confidence": "high",
                    "verification_status": "secondary_provider_transcription_of_company_register",
                    "relationship_type": "czech_entity_ownership_and_management",
                    "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
                    "excerpt": "KAMITEKA CZ s.r.o., IČO 08578508, C 321333: Ivan Savickij — jednatel and společník from 24.06.2024; 100% obchodní podíl. Historical shareholders Boris Pogorelskii, Sergey Novikov and Alexej Bobkov shown ending 24.06.2024."
                },
                {
                    "name": "KAMITEKA CZ ↔ VOLTER Tech — historical personnel overlap through Boris Pogorelskii and Sergey Novikov",
                    "entity_type": "historical_corporate_personnel_overlap",
                    "role": "The KAMITEKA CZ company-register-derived profile lists Boris Pogorelskii and Sergey Novikov among its historical shareholders (their interests ended 24 June 2024). A separate register-derived profile for VOLTER Tech, s.r.o. (IČO 24232815) lists Sergey Novikov and Boris Pogorelskii as statutory-body members from the company's formation in 2012. This is a meaningful historical common-personnel/corporate-network link between the two Czech companies. It does not establish that either company owned the other, that the overlap continues today, or that a distribution/manufacturing contract exists. The evidence is from secondary presentations of register data and should be upgraded with official justice.cz extracts and historical filed documents.",
                    "confidence": "high",
                    "verification_status": "two_secondary_register_data_profiles_historical_overlap",
                    "relationship_type": "historical_shared_owners_and_management_personnel",
                    "url": "https://rejstrik.penize.cz/rzp/24232815-volter-tech-s-r-o",
                    "excerpt": "KAMITEKA CZ historical shareholders include Boris Pogorelskii and Sergey Novikov until 24.06.2024. VOLTER Tech, s.r.o. (IČO 24232815) profile lists Sergey Novikov and Boris Pogorelskii as statutory-body members from 16.10.2012."
                }
            ]
        },
        {
            "name": "VOLTER official website — factory identity and contact address",
            "ok": True,
            "url": "https://volter.com/contact",
            "results": [
                {
                    "name": "VOLTER Tech — official factory address at Zengrova 131, Kolín IV",
                    "entity_type": "manufacturer_factory_address",
                    "role": "VOLTER's official contact page identifies Zengrova 131, 280 02 Kolín IV, Czech Republic as its factory address. KAMITEKA CZ's official showroom page separately lists the same address and lists VOLTER Series L in its showroom portfolio. Combined with the historical personnel overlap, this supports a stronger corporate-network and operational-proximity lead, while still not proving common ownership, current control, or an authorized-dealer contract.",
                    "confidence": "high",
                    "verification_status": "manufacturer_official_website",
                    "relationship_type": "manufacturer_factory_and_showroom_address_overlap",
                    "url": "https://volter.com/contact",
                    "excerpt": "VOLTER official contact page: FACTORY ADDRESS — Zengrova 131, 280 02 Kolín IV, Czech Republic."
                }
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA CZ s.r.o.", "VOLTER Tech, s.r.o.", "Boris Pogorelskii", "Sergey Novikov", "Ivan Savickij"],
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
        "selected_categories": ["partners", "corporate_structure", "legal_entities"],
        "summary": {
            "research_scope": "KAMITEKA CZ and VOLTER Tech historical corporate personnel overlap, ownership refresh and official factory/showroom address cross-check",
            "checked_at": "2026-12-30",
            "classification": "Register-derived profiles show a historical overlap: Boris Pogorelskii and Sergey Novikov were KAMITEKA CZ shareholders until 2024-06-24 and are listed as VOLTER Tech statutory-body members from 2012. Ivan Savickij is listed as KAMITEKA CZ's 100% shareholder and sole jednatel from 2024-06-24. VOLTER's official factory address matches KAMITEKA CZ's showroom address and KAMITEKA lists VOLTER Series L in its showroom. These facts establish a high-priority historical corporate-network lead and commercial proximity, not a parent/subsidiary relationship, common ownership, current control or formal distribution agreement.",
            "verification_tasks": [
                "Obtain official justice.cz complete historical extracts for KAMITEKA CZ s.r.o. (IČO 08578508) and VOLTER Tech, s.r.o. (IČO 24232815).",
                "Review KAMITEKA CZ filed notarial deed dated 24 June 2024 and shareholder changes.",
                "Verify whether Boris Pogorelskii and Sergey Novikov currently hold any directorship, ownership, beneficial ownership or contractual role in either company.",
                "Request manufacturer confirmation from VOLTER on KAMITEKA's dealer/service status and the nature of the Zengrova 131 premises relationship."
            ]
        },
        "sources": sources,
        "findings": [item for source in sources for item in source["results"]],
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Obtain official Czech register extracts for KAMITEKA CZ and VOLTER Tech",
                "description": "Verify the historical shareholder and statutory-body overlap using official justice.cz extracts and filed documents; do not infer parent/subsidiary status.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Confirm VOLTER–KAMITEKA commercial relationship directly with manufacturer",
                "description": "Ask VOLTER to confirm whether KAMITEKA is or was an authorized dealer, service partner, showroom host, tenant, or another type of commercial counterparty.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
