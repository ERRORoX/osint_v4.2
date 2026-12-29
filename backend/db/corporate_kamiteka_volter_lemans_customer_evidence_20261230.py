"""VOLTER legal-entity/personnel refresh and LeMans/KAMITEKA customer-project evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-volter-lemans-customer-evidence-20261230-v1"


def load_kamiteka_volter_lemans_customer_evidence():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "VOLTER Tech Czech company-register-derived profile and people links",
            "ok": True,
            "url": "https://www.hlidacstatu.cz/subjekt/VazbyOsoby/24232815",
            "results": [
                {
                    "name": "VOLTER Tech s.r.o. — Czech legal identity, IČO 24232815",
                    "entity_type": "czech_manufacturer_legal_entity",
                    "role": "VOLTER Tech, s.r.o. is a Czech limited-liability company registered under IČO 24232815, file C 200702, founded 16 October 2012. A company-register-derived profile reports its registered seat at Plynárenská 671, Kolín IV, and separately lists Zengrova 131 as its contact address. The legal seat and operational/contact address should not be conflated. The manufacturer website describes VOLTER as a Czech CNC machine manufacturer. This identifies the operating legal entity behind the VOLTER brand but is not an official certified extract.",
                    "confidence": "high",
                    "verification_status": "secondary_provider_transcription_of_czech_company_register_plus_manufacturer_site",
                    "relationship_type": "manufacturer_legal_entity_identity",
                    "url": "https://www.podnikatel.cz/rejstrik/volter-tech-s-r-o-24232815/",
                    "excerpt": "VOLTER Tech, s.r.o.; IČO 24232815; registered 16.10.2012; file C 200702, Municipal Court Prague; registered seat Plynárenská 671, Kolín IV, 280 02; contact address Zengrova 131."
                },
                {
                    "name": "VOLTER Tech — Sergey Novikov and Boris Pogorelskii company links",
                    "entity_type": "manufacturer_shareholder_and_statutory_body_links",
                    "role": "Hlídač státu's company-register-derived people page lists Sergey Novikov as a 40% shareholder from 19 February 2020, Alexey Bobkov as a 20% shareholder from 22 February 2019, and Boris Pogorelskii as a statutory-body member from the company's formation in 2012. The KAMITEKA CZ profile previously reviewed lists Sergey Novikov and Boris Pogorelskii among its historical shareholders until 24 June 2024. This strengthens the historical common-personnel/corporate-network lead. It does not establish common ownership between the companies, beneficial ownership, or a continuing relationship after the KAMITEKA CZ changes.",
                    "confidence": "high",
                    "verification_status": "secondary_register_derived_people_and_company_profiles",
                    "relationship_type": "historical_shared_personnel_and_ownership_network",
                    "url": "https://www.hlidacstatu.cz/subjekt/VazbyOsoby/24232815",
                    "excerpt": "VOLTER Tech: Sergey Novikov — shareholder 40% from 19.02.2020; Alexey Bobkov — shareholder 20% from 22.02.2019; Boris Pogorelskii — statutory-body member from 16.10.2012. KAMITEKA CZ historical profile lists Novikov and Pogorelskii as shareholders until 24.06.2024."
                }
            ]
        },
        {
            "name": "LeMans CNC official contact page — KAMITEKA regional contacts",
            "ok": True,
            "url": "https://lemans-cnc.com/contact/",
            "results": [
                {
                    "name": "LeMans CNC — current manufacturer-domain contact directory lists KAMITEKA across four European markets and UAE",
                    "entity_type": "manufacturer_published_regional_sales_and_service_contacts",
                    "role": "The current LeMans CNC contact page lists KAMITEKA contact details for Czech Republic and Lithuania, and KAMITEKA email contacts for Estonia and Latvia; it also lists a UAE contact using a KAMITEKA-related email/domain and SAIF Zone address. This is direct manufacturer-domain evidence that LeMans publicly routes regional enquiries through KAMITEKA contacts. The page does not define exclusivity, legal agency/distribution terms, territory rights, or a separate UAE incorporated entity. Note that the UAE phone shown is a Lithuanian +370 number, so it should not be described as a UAE local phone.",
                    "confidence": "high",
                    "verification_status": "current_manufacturer_domain_contact_listing",
                    "relationship_type": "manufacturer_published_regional_sales_and_service_channel",
                    "url": "https://lemans-cnc.com/contact/",
                    "excerpt": "LeMans contact page lists Czech Republic: Zengrova 110, info@kamiteka.cz, +420774176616; Lithuania: Vilties str. 11, info@kamiteka.eu, +37060039776; Estonia and Latvia: info@kamiteka.eu; UAE: SAIF zone T5-060, ivan@kamiteka.eu, +370 63333382. Page also describes service organization and distributors."
                }
            ]
        },
        {
            "name": "KAMITEKA published project register — named machine installations",
            "ok": True,
            "url": "https://kamiteka.eu/projects",
            "results": [
                {
                    "name": "KAMITEKA — published LeMans, VOLTER and third-party machine project installations (2022–2025)",
                    "entity_type": "company_published_customer_project_evidence",
                    "role": "KAMITEKA's public project page lists model-specific installations with month/year and country. Examples include LeMans LM4022GF ×2 (Lithuania, March 2025), VOLTER M3020 (Lithuania, March 2025), LeMans LM3015GF (Lithuania, February 2025), Özgenç Makina OMRM 113 (Latvia, October 2024), VOLTER L4020 (Estonia, 9 October 2024), Hwacheon VESTA1000+ (Lithuania, December 2024), and ZMM Bulgaria C400TM (Lithuania, November 2024). These are company-published project claims, not independently customer-confirmed transactions; the public page generally does not disclose customer names, invoices, serial numbers or acceptance certificates. It nevertheless provides concrete model/date/country evidence of a multi-brand installation portfolio.",
                    "confidence": "high",
                    "verification_status": "company_published_project_records_not_customer_independently_confirmed",
                    "relationship_type": "reported_equipment_delivery_installation_projects",
                    "url": "https://kamiteka.eu/projects",
                    "excerpt": "Project page examples: LeMans LM4022GF ×2 — March 2025, Lithuania; VOLTER M3020 — March 2025, Lithuania; LeMans LM3015GF — February 2025, Lithuania; Özgenç Makina OMRM 113 — October 2024, Latvia; VOLTER L4020 — 9 October 2024, Estonia; Hwacheon VESTA1000+ — December 2024, Lithuania; ZMM Bulgaria C400TM — November 2024, Lithuania."
                },
                {
                    "name": "KAMITEKA — inconsistent public project and installed-machine metrics requiring reconciliation",
                    "entity_type": "company_published_metric_discrepancy",
                    "role": "Different current KAMITEKA web properties/pages display materially different scale metrics: the kamiteka.eu homepage advertises 408 projects; kamiteka.cz advertises more than 180 installed machines; a kamiteka.eu projects landing page (category-filtered snapshot) displays 105 projects, around 20 projects per year, 9 years of experience, and coverage in three countries. These metrics may measure different populations, time periods or brands, but no methodology is published to reconcile them. Do not combine them into one verified company-wide total; retain each as a separately attributed company claim and request a dated project ledger.",
                    "confidence": "high",
                    "verification_status": "inconsistent_company_published_metrics_methodology_unavailable",
                    "relationship_type": "scale_metric_discrepancy_and_due_diligence",
                    "url": "https://kamiteka.eu/projects?cat=10",
                    "excerpt": "kamiteka.eu homepage: '408 Projects'; kamiteka.cz homepage: 'More than 180 installed machines'; projects landing page: '105 Projects', 'Each year we complete around 20 projects', '9 Years of experience', '3 countries'."
                }
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA CZ s.r.o.", "VOLTER Tech s.r.o.", "LeMans CNC", "Sergey Novikov", "Boris Pogorelskii"],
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
        "selected_categories": ["partners", "projects", "corporate_structure", "reputation"],
        "summary": {
            "research_scope": "VOLTER legal-entity/personnel refresh, LeMans manufacturer-domain contact confirmation, and KAMITEKA published installation evidence",
            "checked_at": "2026-12-30",
            "classification": "LeMans's current manufacturer-domain contact page lists KAMITEKA contacts across Lithuania, Latvia, Estonia, Czech Republic and UAE. KAMITEKA's own project register gives concrete model/date/country examples for LeMans, VOLTER and other brands, but is not independently customer-confirmed. VOLTER Tech s.r.o. legal identity and historical people links are supported by Czech register-derived profiles; common ownership or contractual distribution remains unproven.",
            "metrics_caveat": "Public KAMITEKA pages display 408 projects, more than 180 installed machines, and 105 projects / around 20 per year / 9 years / 3 countries. These figures are not reconciled and must not be added or treated as one verified metric.",
            "verification_tasks": [
                "Obtain official justice.cz extracts and historical filed documents for VOLTER Tech and KAMITEKA CZ.",
                "Request from LeMans CNC the legal manufacturer identity, registered office, manufacturing site, and the legal status and territory of KAMITEKA's sales/service relationship.",
                "Select a sample of named projects and obtain customer references, signed acceptance certificates, serial numbers or independently accessible customer announcements.",
                "Ask KAMITEKA to reconcile 408 projects, 180+ installed machines and 105 project-page entries using a dated project ledger and clear counting methodology.",
                "Verify whether the UAE contact represents an incorporated entity, branch, free-zone establishment or only a regional sales contact."
            ]
        },
        "sources": sources,
        "findings": [item for source in sources for item in source["results"]],
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Obtain official VOLTER Tech and KAMITEKA CZ historical registry documents",
                "description": "Confirm shareholder and statutory-body overlap from official Czech extracts and filed documents; avoid inferring common ownership or control.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Independently verify a sample of KAMITEKA machine installations",
                "description": "Seek customer-side confirmation, acceptance documents, serial numbers or customer announcements for selected 2024–2025 project entries.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Reconcile KAMITEKA public project-count claims",
                "description": "Request dated project ledger and methodology explaining 408 projects, 180+ installed machines and 105 projects shown on a project landing page.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
