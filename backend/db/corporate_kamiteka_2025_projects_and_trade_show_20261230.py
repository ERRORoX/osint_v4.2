"""Newly observed 2025 KAMITEKA project records and external trade-show catalogue evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_2025_projects_and_trade_show_20261230-v1"


def load_kamiteka_2025_projects_and_trade_show():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA — 2025 LeMans and Volter installation/project records",
            "entity_type": "company_published_customer_project_claim",
            "role": "The current KAMITEKA project register contains multiple 2025 project cards: two LeMans LM4022GF machines installed in Lithuania in March 2025; a Volter M3020 CNC router installed in Lithuania in March 2025; and additional LeMans LM3015GF, LM3015OT and iBend series installations listed in January–February 2025. These records extend the previously captured project chronology into 2025 and show continuing sales/installation activity for the LeMans own-brand range and Volter equipment. The source is KAMITEKA's own website; the cards do not identify end customers, serial numbers, invoices or acceptance certificates and do not independently prove manufacturer authorization for Volter.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "Projects page lists LeMans LM4022GF × 2 — Lithuania, March 2025; Volter M3020 — Lithuania, March 2025; LeMans LM3015GF and LM3015OT — Lithuania, February 2025; and LeMans LM3015OT 4kW / LM4022GF / iBend series — Lithuania, January 2025.",
            "confidence": "medium",
            "verification_status": "2025_company_published_project_records_customer_and_independent_confirmation_pending",
            "relationship_type": "company_published_2025_machine_sales_and_installation_claims"
        },
        {
            "name": "KAMITEKA — TECH INDUSTRY 2025 exhibitor catalogue and declared trademarks",
            "entity_type": "third_party_trade_show_exhibitor_record",
            "role": "The TECH INDUSTRY 2025 organiser's exhibitor catalogue lists Kamiteka as a Lithuanian exhibitor, gives its Vilnius address, website, email and telephone, and lists LeMans, Eckert, Transfluid, Kimla and Thunderlaser under 'Trademarks'. This is externally hosted event-catalogue evidence that KAMITEKA presented these brands in its trade-show portfolio in 2025. It does not establish that each brand appointed KAMITEKA as an exclusive or currently authorized distributor; the label 'Trademarks' is the organiser's catalogue classification and should be treated as portfolio/exhibitor evidence only.",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
            "excerpt": "TECH INDUSTRY 2025 exhibitor entry: Kamiteka, Lithuania; contact details match kamiteka.eu; Trademarks: LeMans, Eckert, Transfluid, Kimla, Thunderlaser.",
            "confidence": "high",
            "verification_status": "third_party_trade_show_catalogue_record_brand_portfolio_not_dealer_authorization",
            "relationship_type": "trade_show_exhibitor_brand_portfolio_declaration"
        }
    ]
    sources = [{"name": x["entity_type"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "KAMITEKA", "LeMans", "Volter", "Eckert", "Transfluid", "Kimla", "Thunderlaser"],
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
        "selected_categories": ["partners", "customer_projects", "trade_show_exhibitor_evidence", "brand_portfolio"],
        "summary": {
            "research_scope": "New 2025 project-register entries and the external TECH INDUSTRY 2025 exhibitor catalogue.",
            "checked_at": "2026-12-30",
            "classification": "The KAMITEKA website publishes 2025 LeMans and Volter installation/project records. The TECH INDUSTRY 2025 organiser independently hosts an exhibitor entry with KAMITEKA's contact details and a five-brand trademark list. These sources strengthen the chronology and corroborate public brand-portfolio presentation, but neither establishes end-customer identity or current manufacturer-authorized dealership status.",
            "verification_tasks": [
                "Identify the end customers for the two LeMans LM4022GF and Volter M3020 projects listed for March 2025 and seek independent confirmation.",
                "Ask Volter, Eckert and Transfluid to confirm the exact KAMITEKA appointment, territories, product scope and validity dates.",
                "Preserve the TECH INDUSTRY catalogue as external exhibitor evidence, not as proof of exclusivity or manufacturer authorization."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Verify 2025 LeMans and Volter projects with end customers",
                "description": "Use the project cards to identify customer-side references and request confirmation of model, country and installation period.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Confirm KAMITEKA's current status with Volter, Eckert and Transfluid",
                "description": "Request manufacturer confirmation of territory, product scope, appointment type and validity dates; do not infer authorization from a trade-show brand list.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
