"""Persist the completed Sherlock lookup for ozgencmachine.com without inferring corporate ties."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_sherlock_ozgenc_domain_query_20261230-v1"


def load_kamiteka_sherlock_ozgenc_domain_query():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Sherlock domain lookup completed: ozgencmachine.com",
            "entity_type": "completed_osint_query",
            "role": (
                "User-provided Sherlock/Eye of God result for ozgencmachine.com reported IP "
                "134.122.92.153, Frankfurt am Main, Germany, DigitalOcean/AS14061, datacenter, "
                "and no PTR. Independent passive DNS/reverse-IP sources also associate "
                "134.122.92.153 with ozgencmachine.com. This is hosting metadata only; shared "
                "hosting does not establish common ownership, a KAMITEKA relationship, or "
                "official Özgenç dealership."
            ),
            "confidence": "medium",
            "verification_status": "completed_user_supplied_lookup_independently_correlated_hosting_metadata_not_partner_evidence",
            "relationship_type": "search_audit_only",
            "url": "https://internetdata.io/tilda.md",
            "excerpt": (
                "InternetData's passive DNS/reverse-IP page lists ozgencmachine.com among "
                "domains resolving to 134.122.92.153; the same address is announced by "
                "AS14061 DigitalOcean in Germany. This does not prove corporate affiliation."
            ),
        }
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Özgenç Makina", "Ozgenc Machine"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "profile_enrichment",
        "selected_categories": ["digital_presence", "search_audit"],
        "summary": {
            "research_scope": "Sherlock/Eye of God domain lookup for ozgencmachine.com",
            "checked_at": "2026-12-30",
            "query_tool": "Sherlock / Eye of God",
            "queries_completed": ["ozgencmachine.com"],
            "result": "134.122.92.153; Frankfurt am Main, Germany; DigitalOcean/AS14061; PTR not defined; datacenter.",
            "deduplication_instruction": "Do not repeat this exact Sherlock domain lookup unless a different lookup mode or new verification need justifies rerunning it.",
            "evidentiary_limit": "IP/hosting and shared-hosting data are not proof of ownership, partnership, supplier status, or authorized dealership. No co-hosted domains are classified as partners.",
            "privacy_filter": "Only corporate domain and technical hosting metadata are retained; no personal identifiers are included."
        },
        "sources": [{
            "name": "Sherlock / Eye of God — user-provided Özgenç domain lookup, cross-checked against passive DNS",
            "ok": True,
            "url": "https://internetdata.io/tilda.md",
            "results": findings
        }],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Verify KAMITEKA's claimed relationship with Özgenç directly with the manufacturer",
            "description": "Check the official Özgenç dealer locator/contact response for KAMITEKA, territory, product scope, validity dates and exclusivity. Do not infer appointment from shared hosting or catalog/project mentions.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
