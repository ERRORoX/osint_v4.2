"""TIGEMMA legal-entity, certification and Lithuania export-footprint follow-up."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-tigemma-legal-export-followup-20261230-v1"


def load_kamiteka_tigemma_legal_export_followup():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "Czech ARES — TIGEMMA legal entity",
            "ok": True,
            "url": "https://ares.gov.cz/ekonomicke-subjekty?ico=64088952",
            "results": [{
                "name": "TIGEMMA, spol. s r.o. — Czech legal entity IČO 64088952",
                "entity_type": "manufacturer_legal_entity",
                "role": "The Czech Administrative Register of Economic Subjects (ARES) identifies TIGEMMA, spol. s r.o., IČO 64088952, legal form 112, registered address Bělotín 36, 75364 Bělotín. This anchors the manufacturer brand to a specific Czech legal entity. ARES listing alone does not establish a KAMITEKA commercial relationship.",
                "confidence": "high",
                "verification_status": "official_czech_ares_entity_record",
                "relationship_type": "manufacturer_legal_identity",
                "url": "https://ares.gov.cz/ekonomicke-subjekty?ico=64088952",
                "excerpt": "ARES result: IČO 64088952; obchodní název TIGEMMA, spol. s r.o.; právní forma 112; sídlo č.p. 36, 75364 Bělotín."
            }]
        },
        {
            "name": "TIGEMMA official ISO 9001 certificate",
            "ok": True,
            "url": "https://www.tigemma.cz/files/contentFiles/tigemma-cert-9001-2024-en.pdf",
            "results": [{
                "name": "TIGEMMA — ISO 9001:2016 certification for development, production, sale and service of industrial filtration/exhaust systems",
                "entity_type": "manufacturer_quality_certification",
                "role": "A certificate published on TIGEMMA's own domain identifies TIGEMMA, spol. s r.o., Bělotín 36, and certifies its quality-management system for development, production, sale and service of industrial filtration and exhaust systems, among other engineering activities. The certificate states validity through 2 September 2027. This supports manufacturing capability and quality-system claims; it does not prove KAMITEKA is an authorized distributor.",
                "confidence": "high",
                "verification_status": "manufacturer_published_certificate",
                "relationship_type": "manufacturer_quality_certification",
                "url": "https://www.tigemma.cz/files/contentFiles/tigemma-cert-9001-2024-en.pdf",
                "excerpt": "Certificate No. 696a CSM-24-02 / EN; TIGEMMA, spol. s r.o.; development, production, sale and service of industrial filtration and exhaust systems; recertification 03.09.2024; valid until 02.09.2027."
            }]
        },
        {
            "name": "Olomouc Region — TIGEMMA company profile and export markets",
            "ok": True,
            "url": "https://www.olkraj.cz/uploads/news/12717/doc/vyznamne-firmy-olomouckeho-kraje-2023.pdf",
            "results": [{
                "name": "TIGEMMA — regional company profile reports exports to Lithuania",
                "entity_type": "manufacturer_export_market_evidence",
                "role": "An Olomouc Region company profile identifies TIGEMMA, spol. s r.o., Bělotín 36, and reports exports including filtration equipment and cutting tables to Lithuania among other countries. This is evidence of TIGEMMA's reported Lithuania export footprint, but it does not identify the buyer, intermediary, customer, shipment date or any transaction with MB KAMITEKA. It must not be used to infer a supplier relationship with KAMITEKA.",
                "confidence": "medium",
                "verification_status": "regional_government_company_profile_export_claim",
                "relationship_type": "manufacturer_export_market_lithuania",
                "url": "https://www.olkraj.cz/uploads/news/12717/doc/vyznamne-firmy-olomouckeho-kraje-2023.pdf",
                "excerpt": "The regional profile lists TIGEMMA, spol. s r.o.; export countries include Lithuania; export products include filtration equipment and cutting tables, among others."
            }]
        },
        {
            "name": "Czech commercial-register-derived profile — TIGEMMA ownership lead",
            "ok": True,
            "url": "https://www.chytryrejstrik.cz/ico-64088952/tigemma-spol-s-r-o",
            "results": [{
                "name": "TROJEK GROUP s.r.o. — reported 100% shareholder of TIGEMMA since 21 November 2023",
                "entity_type": "manufacturer_ownership_lead",
                "role": "A Czech register-derived company profile reports TROJEK GROUP s.r.o. as the sole 100% shareholder of TIGEMMA from 21 November 2023 and lists two managing directors. Treat this as a secondary-source ownership lead pending confirmation from a current official justice.cz extract; do not use it as final verified beneficial-ownership evidence.",
                "confidence": "medium",
                "verification_status": "secondary_register_derived_pending_official_extract",
                "relationship_type": "reported_shareholder_control",
                "url": "https://www.chytryrejstrik.cz/ico-64088952/tigemma-spol-s-r-o",
                "excerpt": "Společníci: TROJEK GROUP s.r.o. — 1 100 000 Kč (100%) od 21.11.2023."
            }]
        }
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "TIGEMMA, spol. s r.o.", "TROJEK GROUP s.r.o."],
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
        "selected_categories": ["partners", "corporate_structure", "manufacturer_identity", "exports"],
        "summary": {
            "research_scope": "TIGEMMA legal identity, quality certification, reported export footprint and ownership lead",
            "checked_at": "2026-12-30",
            "classification": "TIGEMMA, spol. s r.o. is anchored to Czech IČO 64088952 and publishes an ISO 9001:2016 certificate covering industrial filtration/exhaust systems. A regional government company profile reports exports of filtration equipment to Lithuania, but does not name KAMITEKA or a buyer. TROJEK GROUP is reported as 100% shareholder by a secondary register-derived profile and requires official-extract confirmation. None of these facts proves a direct TIGEMMA–KAMITEKA contract.",
            "verification_tasks": [
                "Obtain current official justice.cz extract and collection-of-documents records for TIGEMMA, including shareholder and statutory-body history.",
                "Ask TIGEMMA to identify Lithuanian sales channels or customers and whether MB KAMITEKA is one of them.",
                "Obtain a direct TIGEMMA confirmation of KAMITEKA's reseller/distributor appointment and territory.",
                "Where possible, identify shipment or customer-side evidence for TIGEMMA filtration systems delivered into Lithuania."
            ]
        },
        "sources": sources,
        "findings": [item for source in sources for item in source["results"]],
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm TIGEMMA ownership and control from official Czech registry documents",
                "description": "Verify the reported TROJEK GROUP 100% shareholding and current managing directors using official justice.cz extracts and filed documents.",
                "priority": "medium",
                "status": "pending"
            },
            {
                "title": "Trace TIGEMMA exports to Lithuania and test for a KAMITEKA connection",
                "description": "The regional government profile reports Lithuania among TIGEMMA export markets but does not name the buyer. Seek named customer references, shipment records or a manufacturer confirmation before linking the export to KAMITEKA.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
