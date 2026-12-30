"""Persist completed Sherlock lookup for tigemma.cz; hosting metadata is not partner evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_sherlock_tigemma_domain_query_20261230-v1"


def load_kamiteka_sherlock_tigemma_domain_query():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [{
        "name": "Sherlock domain lookup completed: tigemma.cz",
        "entity_type": "completed_osint_query",
        "role": (
            "User-provided Sherlock/Eye of God result for tigemma.cz reported IP 185.58.41.14, "
            "Brno, Czechia, MasterDC s.r.o./AS24971, PTR 185-58-41-14.static.masterinter.net, "
            "and datacenter hosting. This is technical hosting metadata only. It does not prove "
            "that the IP is controlled by TIGEMMA, that other sites on the IP share ownership, "
            "or that TIGEMMA has appointed KAMITEKA as a dealer or partner."
        ),
        "confidence": "low",
        "verification_status": "completed_user_supplied_hosting_metadata_not_independently_verified_not_partner_evidence",
        "relationship_type": "search_audit_only",
        "url": "https://www.tigemma.cz/",
        "excerpt": (
            "Sherlock/Eye of God result supplied by user: 185.58.41.14; MasterDC s.r.o.; "
            "AS24971; Brno, Czechia; PTR 185-58-41-14.static.masterinter.net; datacenter."
        ),
    }]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "TIGEMMA"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "profile_enrichment",
        "selected_categories": ["digital_presence", "search_audit"],
        "summary": {
            "research_scope": "Sherlock/Eye of God domain lookup for tigemma.cz",
            "checked_at": "2026-12-30",
            "query_tool": "Sherlock / Eye of God",
            "queries_completed": ["tigemma.cz"],
            "result": "185.58.41.14; Brno, Czechia; MasterDC s.r.o./AS24971; PTR 185-58-41-14.static.masterinter.net; datacenter.",
            "deduplication_instruction": "Do not repeat this exact Sherlock lookup unless a different lookup mode or new verification need justifies rerunning it.",
            "evidentiary_limit": "IP, ASN, geolocation and PTR metadata are hosting facts, not proof of domain ownership, supplier status, dealership or partnership. No co-hosted domains are classified as partners.",
            "privacy_filter": "Only corporate domain and technical hosting metadata are retained; no personal identifiers are included."
        },
        "sources": [{
            "name": "Sherlock / Eye of God — user-provided TIGEMMA domain lookup",
            "ok": True,
            "url": "https://www.tigemma.cz/",
            "results": findings
        }],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Independently verify KAMITEKA's claimed relationship with TIGEMMA",
            "description": "Check TIGEMMA's official partner/dealer pages or obtain manufacturer-side confirmation for KAMITEKA, territory, product scope, validity dates and exclusivity. Do not infer appointment from IP hosting data or KAMITEKA's own catalogue.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
