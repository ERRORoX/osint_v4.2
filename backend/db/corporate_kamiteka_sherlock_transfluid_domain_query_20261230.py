"""Persist completed Sherlock lookup for transfluid.eu; hosting metadata is not partner evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_sherlock_transfluid_domain_query_20261230-v1"


def load_kamiteka_sherlock_transfluid_domain_query():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [{
        "name": "Sherlock domain lookup completed: transfluid.eu",
        "entity_type": "completed_osint_query",
        "role": (
            "User-provided Sherlock/Eye of God result for the transfluid.eu lookup reported "
            "IP 138.201.222.226, Falkenstein, Germany, Hetzner Online GmbH/AS24940, PTR "
            "amy.svrsh.com, and datacenter hosting. The result does not independently establish "
            "that the IP is currently used by transfluid.eu, that the PTR hostname is controlled "
            "by Transfluid, or that any hosting relationship connects Transfluid and KAMITEKA."
        ),
        "confidence": "low",
        "verification_status": "completed_user_supplied_hosting_metadata_domain_mapping_not_independently_verified_not_partner_evidence",
        "relationship_type": "search_audit_only",
        "url": "https://www.transfluid.eu/",
        "excerpt": (
            "Sherlock/Eye of God result supplied by user: IP 138.201.222.226; Falkenstein, "
            "Germany; Hetzner Online GmbH; AS24940; PTR amy.svrsh.com; datacenter."
        ),
    }]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Transfluid"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "profile_enrichment",
        "selected_categories": ["digital_presence", "search_audit"],
        "summary": {
            "research_scope": "Sherlock/Eye of God domain lookup for transfluid.eu",
            "checked_at": "2026-12-30",
            "query_tool": "Sherlock / Eye of God",
            "queries_completed": ["transfluid.eu"],
            "result": "138.201.222.226; Falkenstein, Germany; Hetzner Online GmbH/AS24940; PTR amy.svrsh.com; datacenter.",
            "deduplication_instruction": "Do not repeat this exact Sherlock lookup unless a different lookup mode or new verification need justifies rerunning it.",
            "evidentiary_limit": "The supplied result does not show a domain-to-IP evidence record or prove ownership. IP, ASN, geolocation and PTR metadata are hosting facts, not proof of domain ownership, supplier status, dealership or partnership. No co-hosted domains are classified as partners.",
            "privacy_filter": "Only corporate domain and technical hosting metadata are retained; no personal identifiers are included."
        },
        "sources": [{
            "name": "Sherlock / Eye of God — user-provided Transfluid domain lookup",
            "ok": True,
            "url": "https://www.transfluid.eu/",
            "results": findings
        }],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Verify KAMITEKA's claimed commercial relationship with Transfluid",
            "description": "Check Transfluid's official sales network and obtain manufacturer-side confirmation for KAMITEKA, territory, product scope and validity dates. Do not infer appointment from IP hosting metadata or KAMITEKA catalogue references.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
