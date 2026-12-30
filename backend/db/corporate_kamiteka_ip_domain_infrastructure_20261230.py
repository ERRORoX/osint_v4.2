"""Record the newly observed LeMans domain/IP infrastructure lead for MB KAMITEKA.

The reverse-IP association is a technical lead, not proof of domain ownership,
server ownership, or a formal manufacturer/distributor appointment.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-ip-domain-lemans-infrastructure-20261230-v1"


def load_kamiteka_ip_domain_infrastructure():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "LeMans", "lemans-cnc.com"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners", "products_brands", "digital_presence"],
        "started_at": "2026-12-30T00:00:00+00:00",
        "summary": {
            "research_scope": "LeMans brand domain and IP infrastructure lead",
            "checked_at": "2026-12-30",
            "classification": "The BGP.he.net reverse-IP/network table associates 212.24.97.17 with lemans-cnc.com and shows nr6u.l.dedikuoti.lt as the PTR hostname. This is an infrastructure association lead only. The PTR hostname itself belongs to the hosting-provider naming domain; the table does not establish that KAMITEKA owns the IP, server, or domain. Existing LeMans manufacturer-domain materials separately list KAMITEKA as a regional sales contact. LeMans remains classified as a KAMITEKA own-brand/commercial channel, not an external partner.",
            "ip_context": {
                "ip": "212.24.97.17",
                "ptr_hostname": "nr6u.l.dedikuoti.lt",
                "associated_domain_observed": "lemans-cnc.com",
                "provider_reported_by_user_lookup": "UAB Interneto vizija",
                "asn_reported_by_user_lookup": "AS212531 Interneto vizija",
                "geolocation_reported_by_user_lookup": {
                    "country": "Lithuania",
                    "city": "Vilnius",
                    "timezone": "Europe/Vilnius"
                },
                "caveat": "Provider, ASN and geolocation fields above were supplied by the user from an IP lookup and have not been independently re-verified in this research run. IP geolocation is approximate and is not retained as proof of a KAMITEKA office or physical server location."
            },
            "limitations": [
                "Reverse-IP association datasets may be historical, incomplete, or based on observations; they do not prove current A/AAAA resolution or exclusive hosting.",
                "PTR hostname is nr6u.l.dedikuoti.lt, not lemans-cnc.com.",
                "No conclusion is made about legal ownership of the IP, server, or domain.",
                "No new external partner is added from this infrastructure evidence."
            ],
            "next_research_step": "Identify the actual OEM factories for LeMans-branded machines by matching model numbers, manuals, CE declarations, manufacturer plates and product-specific technical documentation; do not infer a factory from the shared IP."
        },
        "sources": [
            {
                "name": "BGP.he.net — 212.24.96.0/22 reverse-DNS and associated-domain table",
                "ok": True,
                "url": "https://bgp.he.net/net/212.24.96.0/22",
                "results": [
                    {
                        "name": "212.24.97.17 — LeMans domain/IP infrastructure association",
                        "entity_type": "infrastructure_ip",
                        "role": "The public network table displays 212.24.97.17 with PTR hostname nr6u.l.dedikuoti.lt and associates lemans-cnc.com with the address. Record this as a technical infrastructure lead only. The PTR value is the dedikuoti.lt hostname; the domain association does not establish ownership, exclusive hosting, or a direct PTR record for lemans-cnc.com.",
                        "confidence": "medium",
                        "verification_status": "third_party_reverse_ip_association_unverified",
                        "relationship_type": "brand_domain_infrastructure_association",
                        "url": "https://bgp.he.net/net/212.24.96.0/22",
                        "excerpt": "BGP.he.net network table entry: 212.24.97.17 | nr6u.l.dedikuoti.lt | lemans-cnc.com."
                    },
                    {
                        "name": "lemans-cnc.com — domain associated with the observed LeMans infrastructure IP",
                        "entity_type": "infrastructure_domain_association",
                        "role": "The domain appears in the BGP.he.net reverse-IP/network dataset alongside 212.24.97.17. This supports an observed technical association between the LeMans domain and the IP address, but does not identify the registrant, server operator, or legal owner.",
                        "confidence": "medium",
                        "verification_status": "third_party_reverse_ip_association_unverified",
                        "relationship_type": "technical_domain_ip_association",
                        "url": "https://bgp.he.net/net/212.24.96.0/22",
                        "excerpt": "The 212.24.97.17 row associates lemans-cnc.com with PTR hostname nr6u.l.dedikuoti.lt."
                    }
                ]
            },
            {
                "name": "User-provided IP lookup output — network metadata",
                "ok": True,
                "results": []
            },
            {
                "name": "LeMans official contact page — KAMITEKA regional contact cross-reference",
                "ok": True,
                "url": "https://lemans-cnc.com/contact/",
                "results": [
                    {
                        "name": "KAMITEKA — published LeMans regional sales contact",
                        "entity_type": "own_brand_regional_sales_contact",
                        "role": "The LeMans contact page lists KAMITEKA's corporate contact for the Baltic region. This is evidence of a published commercial contact/channel for the KAMITEKA own-brand ecosystem, not an external supplier or partner relationship.",
                        "confidence": "high",
                        "verification_status": "brand_site_company_contact_listing",
                        "relationship_type": "own_brand_regional_sales_contact",
                        "url": "https://lemans-cnc.com/contact/",
                        "excerpt": "LeMans contact page publishes KAMITEKA corporate contact details for the Baltic region."
                    }
                ]
            }
        ]
    }
    return save_research_report(report)
