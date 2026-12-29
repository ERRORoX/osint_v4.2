"""Public Czech contract-register evidence and a new BOCHU relationship lead."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_czech_public_contracts_and_bochu_lead_20261230-v1"


def load_kamiteka_czech_public_contracts_and_bochu_lead():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA CZ s.r.o. — public contract for VOLTER S100 CNC portal router, Šumperk railway school (2021)",
            "entity_type": "public_contract_transaction_evidence",
            "role": "The Czech public contracts register identifies KAMITEKA CZ s.r.o. (IČO 08578508) as the contractual counterparty for a supply contract titled 'dodávka CNC portálová frézka VOLTER S100' with Střední škola železniční, technická a služeb, Šumperk (IČO 00851167). The contract was concluded and published on 13 April 2021. Registered value: CZK 231,400 excluding VAT / CZK 279,994 including VAT. This is strong independent evidence of a documented commercial transaction involving a named VOLTER S100 machine and KAMITEKA CZ. The public register proves the contract and its stated subject/value; it does not by itself prove final acceptance, payment or ongoing warranty performance.",
            "url": "https://smlouvy.gov.cz/smlouva/16226771",
            "excerpt": "Contract subject: delivery of CNC portal router VOLTER S100; date 13.04.2021; supplier/contract party KAMITEKA CZ s.r.o., IČO 08578508; CZK 231,400 excl. VAT / CZK 279,994 incl. VAT.",
            "confidence": "high",
            "verification_status": "official_public_contract_register_record_contract_execution_not_independently_confirmed",
            "relationship_type": "volter_s100_supply_contract_to_public_customer"
        },
        {
            "name": "KAMITEKA CZ s.r.o. — public contract for CNC portal router, Academy of Fine Arts Prague (2025)",
            "entity_type": "public_contract_transaction_evidence",
            "role": "The Czech public contracts register records a contract between Akademie výtvarných umění v Praze (IČO 60461446) and KAMITEKA CZ s.r.o. (IČO 08578508) for 'CNC portálová frézka pro modelářskou dílnu'. Contract date 23 July 2025; published 30 July 2025; value CZK 772,750 excluding VAT / CZK 935,027.50 including VAT. The associated procurement procedure describes one CNC portal router including transport, installation, operator training, inspection and service; the procedure lists KAMITEKA CZ and PEDDY Group as bidders and the public contract register identifies KAMITEKA CZ as the contract party. The registered contract does not disclose the machine manufacturer/model in the extracted record, so do not attribute this machine to KIMLA, VOLTER or another brand without reading the annex/specification.",
            "url": "https://smlouvy.gov.cz/smlouva/34282621",
            "excerpt": "Contract subject: CNC portal router for the model workshop; signed 23.07.2025; published 30.07.2025; KAMITEKA CZ s.r.o., IČO 08578508; CZK 772,750 excl. VAT / CZK 935,027.50 incl. VAT. Procurement scope includes delivery, installation, training, inspection and service.",
            "confidence": "high",
            "verification_status": "official_public_contract_register_record_machine_brand_and_performance_acceptance_unresolved",
            "relationship_type": "cnc_router_supply_contract_to_public_customer"
        },
        {
            "name": "KAMITEKA CZ s.r.o. — Czech company register profile and 2024 ownership/control update",
            "entity_type": "corporate_registry_profile_secondary_aggregation",
            "role": "A Czech registry-data aggregation page reports KAMITEKA CZ s.r.o. (IČO 08578508; established 3 October 2019; registered seat Malešická 2855/2b, Prague; file C 321333) and records Ivan Savickij as managing director and sole shareholder from 24 June 2024. It also lists earlier shareholders/directors before that date. Treat this as a secondary aggregation of registry data and verify current particulars against the official Czech Commercial Register before relying on them for legal conclusions. This record supports a corporate-person control lead, not by itself proof of a wider consolidated corporate group.",
            "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
            "excerpt": "KAMITEKA CZ s.r.o.; IČO 08578508; formed 03.10.2019; Ivan Savickij shown as managing director and sole shareholder from 24.06.2024; earlier ownership relationships are historical.",
            "confidence": "medium",
            "verification_status": "secondary_registry_aggregation_official_register_crosscheck_pending",
            "relationship_type": "kamiteka_cz_corporate_control_and_ownership_lead"
        },
        {
            "name": "BOCHU / FSCUT — KAMITEKA authorized representative claim (2026, company-published)",
            "entity_type": "company_published_partner_claim",
            "role": "KAMITEKA's LinkedIn company profile reproduces a post by its CEO stating that, after years of direct cooperation with BOCHU (FSCUT), KAMITEKA has officially become an authorized BOCHU representative, with factory training, technical support and spare-parts availability. A separate post says KAMITEKA CZ is authorized by BOCHU for wear-parts sales in the Czech Republic and Slovakia. This is a specific and recent company-side claim, useful as a new relationship lead and an example of the type of explicit appointment language to compare against the five brands. No BOCHU-hosted partner locator, announcement or written manufacturer confirmation has yet been located; retain as pending, not manufacturer-confirmed.",
            "url": "https://www.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA post: 'after years of direct cooperation with BOCHU (FSCUT), Kamiteka has officially become an authorized BOCHU representative'; separate post: KAMITEKA CZ authorized for BOCHU wear-parts sales in Czech Republic and Slovakia.",
            "confidence": "medium",
            "verification_status": "company_self_claim_manufacturer_primary_source_confirmation_pending",
            "relationship_type": "bochu_fscut_authorized_representative_claim"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "VOLTER S100", "BOCHU", "FSCUT"],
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
        "selected_categories": ["public_contracts", "customer_projects", "corporate_control", "partners", "products_brands"],
        "summary": {
            "research_scope": "Czech public contract register search for KAMITEKA CZ, VOLTER S100 supply evidence, 2025 CNC router contract, corporate-control lead and BOCHU partner claim",
            "checked_at": "2026-12-30",
            "classification": "Two Czech public-register contracts independently identify KAMITEKA CZ as counterparty: a 2021 VOLTER S100 CNC router supply contract and a 2025 CNC portal-router contract with the Prague Academy of Fine Arts. The 2025 machine's manufacturer/model is not identified in the extracted public record. The BOCHU relationship is currently a KAMITEKA-published authorization claim and awaits manufacturer-side confirmation. KAMITEKA CZ ownership data is from a secondary registry aggregation and should be checked against the official register.",
            "verification_tasks": [
                "Retrieve and inspect the 2025 contract annex 'Kamiteka rs.pdf' to identify the CNC router manufacturer/model and technical specification.",
                "Check whether the 2021 VOLTER S100 contract has a publicly accessible annex or acceptance record.",
                "Obtain customer-side confirmation from both Czech public institutions if installation/performance status is material.",
                "Find a BOCHU-hosted dealer/partner listing or obtain direct manufacturer confirmation of KAMITEKA and the precise Czech/Slovak wear-parts scope.",
                "Cross-check KAMITEKA CZ current shareholder and director details against the official Czech Commercial Register."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Identify machine brand in 2025 AVU contract annex",
                "description": "Retrieve the published attachment 'Kamiteka rs.pdf' from the contract record and extract manufacturer, model, technical specification and any acceptance clauses.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Verify BOCHU authorization from manufacturer",
                "description": "Check BOCHU/FSCUT official partner resources or obtain written confirmation for KAMITEKA and country/product scope.",
                "priority": "medium",
                "status": "pending"
            },
            {
                "title": "Verify KAMITEKA CZ corporate control in official register",
                "description": "Cross-check the secondary registry aggregation against the official Czech Commercial Register, preserving historical shareholder/director dates.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
