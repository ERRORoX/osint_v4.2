"""Persist completed Sherlock domain lookups for BOCHU without storing personal data."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_sherlock_bochu_domain_queries_20261230-v1"


def load_kamiteka_sherlock_bochu_domain_queries():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Sherlock domain lookup completed: bochu.com",
            "entity_type": "completed_osint_query",
            "role": "User-provided Sherlock/Eye of God domain lookup returned IP 47.103.37.176, geolocated by the tool to Shanghai, China, and attributed to Alibaba Cloud/AS37963; PTR was not defined. This is hosting/network metadata only and does not establish that the IP is controlled by BOCHU, nor any relationship with KAMITEKA. BOCHU's official site is independently confirmed at bochu.com by the manufacturer's official contact page.",
            "confidence": "medium",
            "verification_status": "completed_user_supplied_lookup_network_metadata_not_partner_evidence",
            "relationship_type": "search_audit_only",
            "url": "https://www.bochu.com/contactus_en/",
            "excerpt": "Completed domain lookup for bochu.com; tool output reported IP 47.103.37.176, Alibaba Cloud/AS37963, Shanghai, China, with no PTR. Hosting data is not evidence of a partnership."
        },
        {
            "name": "Sherlock domain lookup completed: bochulaser.com",
            "entity_type": "completed_osint_query",
            "role": "User-provided Sherlock/Eye of God lookup returned no information for bochulaser.com. This records the completed query only; a no-result response does not prove that the domain is unregistered, unrelated to BOCHU, or inactive.",
            "confidence": "low",
            "verification_status": "completed_no_result_from_lookup_tool_not_domain_nonexistence_proof",
            "relationship_type": "search_audit_only",
            "url": "https://www.bochu.com/contactus_en/",
            "excerpt": "Completed lookup for bochulaser.com; Sherlock/Eye of God returned a no-result message."
        }
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "BOCHU", "Shanghai BOCHU Electronic Technology Co., Ltd."],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "registration_number": "304256548", "tax_id": "LT100010424212", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "profile_enrichment",
        "selected_categories": ["digital_presence", "search_audit"],
        "summary": {
            "research_scope": "Sherlock domain-query audit for bochu.com and bochulaser.com",
            "checked_at": "2026-12-30",
            "query_tool": "Sherlock / Eye of God",
            "queries_completed": ["bochu.com", "bochulaser.com"],
            "deduplication_instruction": "Do not repeat these exact Sherlock domain lookups unless a new search mode, source coverage or verification need justifies rerunning them.",
            "evidentiary_limit": "The bochu.com IP/hosting result is user-supplied tool output and is not proof of domain ownership, manufacturer authorization or KAMITEKA partnership. The bochulaser.com no-result response is not proof of nonexistence.",
            "privacy_filter": "Only corporate-domain lookup metadata is retained; no personal identifiers are included."
        },
        "sources": [{
            "name": "Sherlock / Eye of God — user-provided BOCHU domain lookup results",
            "ok": True,
            "url": "https://www.bochu.com/contactus_en/",
            "results": findings
        }],
        "findings": findings,
        "evidence": [],
        "manual_tasks": []
    }
    return save_research_report(report)
