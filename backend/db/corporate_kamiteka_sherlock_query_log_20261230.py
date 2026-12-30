"""Persist completed Sherlock query fingerprints for the MB KAMITEKA dossier.

Only corporate search metadata is stored. Personal data returned by third-party
lookup services is deliberately excluded from this corporate-intelligence record.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_sherlock_email_info_query_20261230-v1"


def load_kamiteka_sherlock_query_log():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    finding = {
        "name": "Sherlock query completed: corporate email info@kamiteka.eu",
        "entity_type": "completed_osint_query",
        "role": "Completed lookup in Sherlock / Eye of God using the corporate email info@kamiteka.eu. The user-provided output reports public-service/domain presence at anomalya.ru, carrotquest.io and pintosevich.com. Treat these as search leads only: the output does not establish a partner, supplier, customer or contractual relationship with MB KAMITEKA. Do not repeat the exact same Sherlock email query unless new source coverage, a materially different query mode, or a specific verification need justifies a rerun. Personal identifiers and non-corporate records from the raw output were intentionally excluded.",
        "confidence": "medium",
        "verification_status": "completed_user_supplied_sherlock_lookup_not_independently_verified",
        "relationship_type": "search_audit_only",
        "url": "https://kamiteka.eu/contacts",
        "excerpt": "Completed Sherlock lookup for the corporate mailbox info@kamiteka.eu. Reported domain/service matches: anomalya.ru, carrotquest.io, pintosevich.com. These matches are not evidence of partnership."
    }
    source_result = {
        "name": "Sherlock / Eye of God — user-provided result for corporate email",
        "ok": True,
        "url": "https://kamiteka.eu/contacts",
        "results": [
            {
                "name": "anomalya.ru",
                "entity_type": "domain_mention",
                "role": "Reported by Sherlock as a site where the corporate email appeared; exact underlying record not independently reviewed.",
                "confidence": "low",
                "verification_status": "user_supplied_tool_output_unverified"
            },
            {
                "name": "carrotquest.io",
                "entity_type": "domain_mention",
                "role": "Reported by Sherlock as a site where the corporate email appeared; exact underlying record not independently reviewed.",
                "confidence": "low",
                "verification_status": "user_supplied_tool_output_unverified"
            },
            {
                "name": "pintosevich.com",
                "entity_type": "domain_mention",
                "role": "Reported by Sherlock as a site where the corporate email appeared; exact underlying record not independently reviewed.",
                "confidence": "low",
                "verification_status": "user_supplied_tool_output_unverified"
            }
        ]
    }
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "profile_enrichment",
        "selected_categories": ["digital_presence"],
        "summary": {
            "research_scope": "Sherlock query audit: exact corporate email query info@kamiteka.eu",
            "checked_at": "2026-12-30",
            "query_tool": "Sherlock / Eye of God",
            "query_type": "corporate_email",
            "query_value": "info@kamiteka.eu",
            "completion_status": "completed",
            "reported_domain_matches": ["anomalya.ru", "carrotquest.io", "pintosevich.com"],
            "deduplication_instruction": "Do not repeat the exact same Sherlock lookup for info@kamiteka.eu without a new reason or materially different search mode.",
            "evidentiary_limit": "The result is user-supplied third-party lookup output. Domain presence does not establish a business relationship or partnership with KAMITEKA; exact underlying pages and records have not been independently verified.",
            "privacy_filter": "Personal names, personal phone numbers, Telegram identifiers, citizenship and hotel/travel records were excluded from the corporate dossier."
        },
        "sources": [source_result],
        "findings": [finding],
        "evidence": [],
        "manual_tasks": []
    }
    return save_research_report(report)
