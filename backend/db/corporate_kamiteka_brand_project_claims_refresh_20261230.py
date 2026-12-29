"""Brand-specific project and installation claims published by KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_brand_project_claims_refresh_20261230-v1"


def load_kamiteka_brand_project_claims_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA — KIMLA machine installation/project claims in Lithuania (2022–2024)",
            "entity_type": "company_published_customer_project_claim",
            "role": "KAMITEKA's public project catalogue lists several KIMLA machines installed or delivered in Lithuania: KIMLA PowerCut 3015 (July 2022); KIMLA 2141 Linear (March and November 2023); KIMLA 2141 5D (November 2023); KIMLA BPF1216 (September 2024); and KIMLA BPF2131 (October 2024). These entries indicate repeated KIMLA-related project activity claimed by KAMITEKA over multiple years. The public listing does not identify end customers, serial numbers, invoices or acceptance certificates, so it is not independent proof of completed installations or current authorized-dealer status.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "KIMLA PowerCut 3015 — July 2022, Lithuania; KIMLA 2141 Linear — March/November 2023, Lithuania; KIMLA 2141 5D — November 2023, Lithuania; KIMLA BPF1216 — September 2024, Lithuania; KIMLA BPF2131 — October 2024, Lithuania.",
            "confidence": "medium",
            "verification_status": "company_published_project_claim_customer_independent_confirmation_pending",
            "relationship_type": "kimla_machine_project_delivery_claim"
        },
        {
            "name": "KAMITEKA — Özgenç Makina OMRM 113 project claim in Latvia (October 2024)",
            "entity_type": "company_published_customer_project_claim",
            "role": "KAMITEKA's public project catalogue lists an Özgenç Makina OMRM 113 profile-cutting machine in Latvia, dated October 2024. The listing supports a concrete historical commercial/project association between KAMITEKA and Özgenç equipment, beyond the homepage logo and catalogue product pages. However, the page does not name the customer or provide a serial number, invoice, acceptance document or manufacturer confirmation; therefore it does not establish an authorized dealership.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "Ozgenc Makina OMRM 113 — CNC Type: Profile cutting machine; installed October 2024; Country: Latvia.",
            "confidence": "medium",
            "verification_status": "company_published_project_claim_customer_independent_confirmation_pending",
            "relationship_type": "ozgenc_machine_project_delivery_claim"
        },
        {
            "name": "KAMITEKA — published operating footprint and project-volume claims",
            "entity_type": "company_published_operational_metrics",
            "role": "KAMITEKA's current projects page states 408 projects, four countries (Lithuania, Latvia, Estonia and Czechia), more than ten years from delivery to calibration, and a 48-hour service-reaction SLA. The same page describes delivery, installation, operator training and service by its own team. These are company-published operational claims and should not be treated as independently audited performance metrics. They help contextualize the scale and geographic scope of the company's own project portfolio.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "408 projects; countries LT, LV, EE, CZ; 10+ years from delivery to calibration; service reaction (SLA) 48 h; company says own engineers handle delivery, installation, operator training and service.",
            "confidence": "medium",
            "verification_status": "current_company_published_operational_metrics",
            "relationship_type": "company_claimed_project_and_service_footprint"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KIMLA", "Özgenç Makina", "OMRM 113", "KIMLA BPF1216", "KIMLA BPF2131"],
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
        "selected_categories": ["partners", "products_brands", "customer_projects", "commercial_footprint"],
        "summary": {
            "research_scope": "Brand-specific KIMLA and Özgenç project claims and KAMITEKA operational metrics",
            "checked_at": "2026-12-30",
            "classification": "KAMITEKA's project catalogue lists repeated KIMLA machine projects in Lithuania from 2022 through 2024 and an Özgenç Makina OMRM 113 project in Latvia in October 2024. These are specific company-published project claims but lack named end customers and independent acceptance evidence. The projects strengthen evidence of actual brand-related commercial activity, not manufacturer authorization. KAMITEKA also claims 408 projects across Lithuania, Latvia, Estonia and Czechia and a 48-hour service response SLA; treat these as company-reported metrics.",
            "verification_tasks": [
                "Open individual KIMLA and Özgenç project records and capture any named customer, project location, installation photographs, machine serial number or acceptance documentation.",
                "Seek independent customer-side confirmation for at least one KIMLA installation and the October 2024 Özgenç OMRM 113 project.",
                "Ask KIMLA and Özgenç whether these KAMITEKA project deliveries were made under an authorized reseller agreement, referral arrangement or another commercial model."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Independently verify KIMLA project installations",
                "description": "Use individual project pages to identify end customers and seek independent confirmation, serial/acceptance documents where public.",
                "priority": "medium",
                "status": "pending"
            },
            {
                "title": "Independently verify Özgenç OMRM 113 Latvia project",
                "description": "Identify the Latvian customer from the project detail and seek customer-side or manufacturer-side confirmation.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
