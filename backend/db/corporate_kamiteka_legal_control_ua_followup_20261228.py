"""Supplemental cross-border legal-control and verification leads for MB KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-legal-control-ua-followup-20261228-v1"


def load_kamiteka_legal_control_ua_followup():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "KAMITEKA Middle East"],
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
        "selected_categories": ["ownership", "locations", "certifications", "risk_compliance"],
        "summary": {
            "research_scope": "cross_border_legal_control_uae_entity_and_insurance_followup",
            "checked_at": "2026-12-28",
            "czech_control_update": "Czech company-register-derived records report that Ivan Savickij became the sole shareholder (100% share) and sole managing director (jednatel) of KAMITEKA CZ s.r.o., IČO 08578508, on 24 June 2024. KAMITEKA's own Lithuanian contact page identifies Ivan Savickij as its CEO, and Lithuanian company profiles list him as MB KAMITEKA manager. This supports a common key-person / management-control link. It does NOT establish that MB KAMITEKA owns KAMITEKA CZ s.r.o., that the Czech entity is a subsidiary, or that the two entities are in a parent-subsidiary relationship.",
            "uae_update": "KAMITEKA Middle East's own site identifies UAE, SAIF Zone, T5-060 and states that Kamiteka Group inaugurated a UAE branch in 2023. The public-facing pages reviewed do not disclose the UAE licensee's legal name, licence number or registered owner. UAE government guidance confirms that the National Economic Register is the official route to query licence details; a company-specific registry result has not yet been obtained.",
            "insurance_update": "If Insurance remains a company-stated liability insurance provider only. The official KAMITEKA page does not disclose policy number, insured legal entity, coverage limit, exclusions or validity dates, and no insurer-side confirmation or certificate was found in the reviewed public material.",
            "classification_rule": "Keep common-person association, UAE branch claim and insurance statement as separate evidence classes. Do not convert any of them into a confirmed subsidiary, licensed UAE legal entity or verified insurance policy without primary documentary evidence."
        },
        "sources": [
            {
                "name": "Czech company-register-derived profile — KAMITEKA CZ s.r.o.",
                "ok": True,
                "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
                "results": [
                    {
                        "name": "Ivan Savickij — sole shareholder and managing director of KAMITEKA CZ s.r.o.",
                        "entity_type": "shareholder_and_statutory_director",
                        "role": "Company-register-derived profile reports Ivan Savickij as the 100% shareholder and sole jednatel of the separate Czech legal entity KAMITEKA CZ s.r.o. from 24 June 2024. This is evidence of control over the Czech entity, not evidence that MB KAMITEKA owns it.",
                        "confidence": "high",
                        "verification_status": "registry_aggregator_record_primary_extract_pending",
                        "relationship_type": "sole_shareholding_and_management_of_czech_entity",
                        "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
                        "excerpt": "The company-register-derived profile lists Ivan Savickij as both jednatel and společník of KAMITEKA CZ s.r.o.; under the relationships section it records his 100% business share from 24.06.2024. The entity is registered under IČO 08578508, file C 321333, at Malešická 2855/2b, Praha 3."
                    },
                    {
                        "name": "KAMITEKA CZ s.r.o. — historical shareholder transition, 2020–2024",
                        "entity_type": "corporate_ownership_history",
                        "role": "Historical register-derived data shows that before 24 June 2024 the Czech company had multiple shareholders; on that date the listed ownership consolidated to Ivan Savickij at 100%. This chronology is relevant to historical control analysis and should be checked against the official collection of documents.",
                        "confidence": "medium",
                        "verification_status": "registry_aggregator_historical_extract_primary_documents_pending",
                        "relationship_type": "historical_shareholder_changes",
                        "url": "https://www.finmag.cz/obchodni-rejstrik/08578508-kamiteka-cz-s-r-o",
                        "excerpt": "The register-derived history lists Boris Pogorelskiy, Sergey Novikov and Alexej Bobkov among former shareholders, with their entries ending on 24 June 2024; Ivan Savickij is listed with a 100% share from 24 June 2024. This is a historical register summary, not proof of any connection between those former shareholders and MB KAMITEKA."
                    }
                ]
            },
            {
                "name": "MB KAMITEKA official contacts and company profile",
                "ok": True,
                "url": "https://kamiteka.eu/contacts",
                "results": [
                    {
                        "name": "Ivan Savickij — CEO named by MB KAMITEKA",
                        "entity_type": "company_management_person",
                        "role": "MB KAMITEKA's own contact page identifies Ivan Savickij as Director/CEO. Combined with the Czech register-derived 100% shareholding record, this creates a cross-entity key-person association; it does not prove corporate ownership by MB KAMITEKA.",
                        "confidence": "high",
                        "verification_status": "official_company_management_statement",
                        "relationship_type": "management_person_link_to_czech_entity_owner",
                        "url": "https://kamiteka.eu/contacts",
                        "excerpt": "The official KAMITEKA contacts page lists Ivan Savickij under the Director role and identifies MB KAMITEKA at its Vilnius address."
                    }
                ]
            },
            {
                "name": "Lithuanian company profile — MB KAMITEKA management reference",
                "ok": True,
                "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
                "results": [
                    {
                        "name": "MB KAMITEKA — manager reference Ivan Savickij",
                        "entity_type": "company_management_person",
                        "role": "Company profile identifies Ivan Savickij as MB KAMITEKA manager, while noting that manager information is not published by the Lithuanian Register of Legal Entities and is sourced from TOP list data. Treat as corroborative secondary data, not an official register extract.",
                        "confidence": "medium",
                        "verification_status": "secondary_company_profile_manager_data",
                        "relationship_type": "management_person_link",
                        "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
                        "excerpt": "The company profile identifies Ivan Savickij as manager and explicitly notes that manager names are not published by the Register of Legal Entities and the name is unverified in the underlying register."
                    }
                ]
            },
            {
                "name": "UAE National Economic Register — official lookup route",
                "ok": True,
                "url": "https://u.ae/en/information-and-services/business/important-digital-services/national-economic-register",
                "results": [
                    {
                        "name": "UAE National Economic Register — licence verification route for KAMITEKA Middle East",
                        "entity_type": "official_registry_lookup_lead",
                        "role": "UAE government guidance identifies the National Economic Register as the official platform for querying business licence details, including licence information and business activities. No KAMITEKA-specific registry result was retrieved, so the UAE licensee remains unidentified.",
                        "confidence": "high",
                        "verification_status": "official_registry_process_not_company_record",
                        "relationship_type": "registry_verification_route",
                        "url": "https://u.ae/en/information-and-services/business/important-digital-services/national-economic-register",
                        "excerpt": "The UAE government describes the National Economic Register as a federal platform providing licence details for existing companies and allowing enquiries on economic licences, activities and trade names."
                    }
                ]
            },
            {
                "name": "KAMITEKA Middle East official UAE contacts",
                "ok": True,
                "url": "https://kamiteka.com/contacts",
                "results": [
                    {
                        "name": "KAMITEKA Middle East — SAIF Zone T5-060 address and executive contact",
                        "entity_type": "uae_branch_operating_location_claim",
                        "role": "Official company contacts page publishes a UAE operating location at SAIF Zone, T5-060 and names Ivan Savickij as CEO. It does not disclose a UAE legal entity name, licence number or registered ownership.",
                        "confidence": "high",
                        "verification_status": "company_published_location_legal_identity_unverified",
                        "relationship_type": "regional_operating_presence",
                        "territory": "United Arab Emirates",
                        "url": "https://kamiteka.com/contacts",
                        "excerpt": "The page labels the location KAMITEKA MIDDLE EAST, UAE, SAIF zone, T5-060 and lists Ivan Savickij as CEO with a UAE telephone number."
                    }
                ]
            },
            {
                "name": "KAMITEKA official insurance statement",
                "ok": True,
                "url": "https://kamiteka.eu/lt/about-us",
                "results": [
                    {
                        "name": "If Insurance — liability insurance statement, certificate not located",
                        "entity_type": "liability_insurance_provider",
                        "role": "KAMITEKA's Lithuanian-language About page says the company's activities are insured by IF civil liability insurance. This is a company-published statement only; no policy document or insurer-side confirmation was located.",
                        "confidence": "medium",
                        "verification_status": "company_statement_only_certificate_and_insurer_confirmation_pending",
                        "relationship_type": "civil_liability_insurance",
                        "url": "https://kamiteka.eu/lt/about-us",
                        "excerpt": "The official Lithuanian About page states: 'Įmonės veikla apdrausta IF draudimo civilinės atsakomybės draudimu' (the company's activities are insured by IF civil liability insurance). No policy number, insured legal entity, limit, exclusions or validity dates are disclosed."
                    }
                ]
            }
        ]
    }
    return save_research_report(report)
