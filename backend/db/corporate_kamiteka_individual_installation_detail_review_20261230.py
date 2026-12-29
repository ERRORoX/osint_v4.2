"""Individual KAMITEKA project-page review for KIMLA and Ozgenc installations."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_individual_installation_detail_review_20261230-v1"


def load_kamiteka_individual_installation_detail_review():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA project-page installation record — Ozgenc Makina OMRM 113, Latvia, October 2024",
            "entity_type": "company_published_installation_record",
            "role": "The individual KAMITEKA project page identifies an Ozgenc Makina OMRM 113 double-head profile-cutting machine as installed in Latvia in October 2024. It describes a three-image gallery showing the profile cutting machine, pneumatic controls and electrical cabinet, and gives machine specifications (5.5 kW, 6–8 bar, 1,185 kg). This is more detailed than the summary card and is a specific installation claim with visual/configuration detail. The page remains KAMITEKA-authored; it does not name the end customer, identify a serial number, provide an acceptance certificate or independently establish Özgenç dealership authorization.",
            "url": "https://kamiteka.eu/projects/ozgenc-makina-omrm-113-2024-10",
            "excerpt": "Ozgenc Makina OMRM 113 installation; Installed October 2024; Country Latvia; 5.5 kW; 6–8 bar; 1,185 kg; page describes three images including pneumatic controls and electrical cabinet.",
            "confidence": "medium",
            "verification_status": "detailed_company_published_installation_claim_customer_and_manufacturer_confirmation_pending",
            "relationship_type": "ozgenc_machine_installation_project_claim"
        },
        {
            "name": "KAMITEKA project-page installation record — KIMLA BPF2131, Lithuania, October 2024",
            "entity_type": "company_published_installation_record",
            "role": "The individual KAMITEKA project page identifies a KIMLA BPF2131 CNC router as installed in Lithuania in October 2024. It includes a three-image gallery described as showing the worktable, gantry and machining head, plus a short installation narrative. This is a more specific company-published installation record than a brand logo or catalogue listing. It does not identify the end customer, serial number, invoice, acceptance document or manufacturer-side confirmation and therefore does not establish an authorized-dealer appointment.",
            "url": "https://kamiteka.eu/projects/kimla-bpf2131-2024-10",
            "excerpt": "KIMLA BPF2131; CNC router; Installed October 2024; Country Lithuania; gallery described as worktable, gantry and machining head.",
            "confidence": "medium",
            "verification_status": "detailed_company_published_installation_claim_customer_and_manufacturer_confirmation_pending",
            "relationship_type": "kimla_machine_installation_project_claim"
        },
        {
            "name": "Özgenç Makina official dealer locator — public text review did not identify KAMITEKA",
            "entity_type": "manufacturer_dealer_locator_review",
            "role": "Özgenç Makina's official contact page contains an 'Our Dealers' section and says map pins identify the countries where the manufacturer is represented. The accessible page text exposes the manufacturer's own Bursa contact details but no KAMITEKA name or Baltic dealer entry. Because the locator is interactive/map-based and the extracted page text may omit map data, this is an inconclusive negative check, not evidence that KAMITEKA is not a dealer. A direct manufacturer response or inspection of the map data is still required.",
            "url": "https://ozgencmachine.com/contact",
            "excerpt": "Our Dealers; 'Hover or tap a pin to see the country where Özgenç Makina is represented'; accessible text lists M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti., Bursa, Turkey, but no KAMITEKA dealer name in the extracted text.",
            "confidence": "medium",
            "verification_status": "official_locator_review_inconclusive_interactive_map_not_fully_resolved",
            "relationship_type": "manufacturer_dealer_locator_negative_check_inconclusive"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Özgenç Makina", "Ozgenc Makina OMRM 113", "KIMLA BPF2131"],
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
        "selected_categories": ["partners", "customer_projects", "manufacturer_verification", "installation_evidence"],
        "summary": {
            "research_scope": "Individual project-page inspection for Özgenç OMRM 113 and KIMLA BPF2131, plus official Özgenç dealer-locator text review",
            "checked_at": "2026-12-30",
            "classification": "Both KAMITEKA individual project pages provide concrete machine, country, month and gallery/configuration details for claimed installations. These strengthen the evidence for KAMITEKA-published project activity but remain self-published claims. The official Özgenç dealer locator is interactive; its accessible text does not show KAMITEKA, but this is inconclusive and must not be interpreted as a negative appointment confirmation.",
            "verification_tasks": [
                "Identify the end customer for the Latvian Özgenç OMRM 113 installation and obtain independent customer-side confirmation, ideally with machine serial number or acceptance record.",
                "Identify the end customer for the Lithuanian KIMLA BPF2131 installation and obtain independent customer-side confirmation.",
                "Inspect the underlying interactive map data on Özgenç's official dealer locator or obtain a direct written response from the manufacturer on KAMITEKA's appointment and country scope.",
                "Ask KIMLA to confirm whether KAMITEKA was authorized for Lithuania, Latvia and Estonia during 2022–2024 and whether that status remains current."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Verify Özgenç OMRM 113 Latvia installation with customer",
                "description": "Use the individual project record to identify the customer; request confirmation of installation and model/date, avoiding publication of personal data.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Verify KIMLA BPF2131 Lithuania installation with customer",
                "description": "Seek customer-side confirmation and, if available, serial or acceptance evidence.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Resolve Özgenç official dealer map",
                "description": "Inspect interactive map pins/data or contact the manufacturer directly. Current text extraction is inconclusive.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
