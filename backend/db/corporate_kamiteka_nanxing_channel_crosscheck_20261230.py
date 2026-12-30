"""Persist Nanxing regional channel evidence and KAMITEKA commercial presence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_nanxing_channel_crosscheck_20261230-v1"


def load_kamiteka_nanxing_channel_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "RM Srl — claimed Nanxing distribution for Lithuania",
            "entity_type": "company",
            "role": (
                "RM Srl's Nanxing-specific page states that RM is an official Nanxing distributor "
                "for Greece, Serbia and Lithuania. The same page also uses broader promotional "
                "wording ('Official Distributor Nanxing Italy & Europe'), so the exact geographic "
                "scope should be clarified with Nanxing. This is a distributor claim published by "
                "RM itself; independent manufacturer-side confirmation has not yet been located."
            ),
            "confidence": "medium",
            "verification_status": "distributor_self_claim_primary_manufacturer_confirmation_pending",
            "relationship_type": "claimed_official_distributor",
            "url": "https://www.rmsrl.eu/en/pages/nanxing",
            "excerpt": "RM — Official Distributor for Greece / Serbia / Lithuania; page also describes RM as 'Official Distributor Nanxing Italy & Europe'.",
        },
        {
            "name": "KAMITEKA — Nanxing machinery sales and Baltic service presence",
            "entity_type": "company",
            "role": (
                "KAMITEKA operates a Nanxing-branded microsite on its own kamiteka.eu subdomain, "
                "showing Nanxing woodworking machinery and KAMITEKA's Vilnius contact. Its "
                "services page advertises CNC installation, training, repair, spare parts and "
                "service throughout the Baltic States. This supports a commercial sales/service "
                "relationship with the brand, but does not independently establish authorized "
                "dealer status, exclusivity or a direct supply agreement."
            ),
            "confidence": "high",
            "verification_status": "self_published_brand_portfolio_and_service_presence_authorization_unverified",
            "relationship_type": "commercial_product_portfolio_and_after_sales_service",
            "url": "https://nanxing.kamiteka.eu/",
            "excerpt": "KAMITEKA's Nanxing microsite lists woodworking machinery and KAMITEKA's Vilnius contact; its services page advertises installation, training, service, repair and parts throughout the Baltic States.",
        },
        {
            "name": "Nanxing Machinery Co., Ltd. — official manufacturer contact and global sales network",
            "entity_type": "company",
            "role": (
                "Nanxing's official overseas website describes a worldwide sales and service network, "
                "publishes its Dongguan headquarters and sales contact, and states that products are "
                "sold in more than 40 countries. The public pages reviewed do not identify KAMITEKA "
                "or confirm RM's Lithuania appointment. This is the primary-source route for written "
                "verification of both channel relationships."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_contact_published_specific_dealer_appointments_not_confirmed",
            "relationship_type": "manufacturer_and_confirmation_route",
            "url": "https://www.nanxingmac.com/",
            "excerpt": "Nanxing describes a large sales and service network worldwide and publishes its headquarters in Dongguan, China, plus sales contact details.",
        },
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Nanxing", "Nanxing Machinery", "RM Srl"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["manufacturer_confirmation", "official_distributor_claims", "regional_channel_overlap"],
        "summary": {
            "research_scope": "Cross-check Nanxing commercial presence at KAMITEKA against the claimed RM Srl distributor territory and Nanxing's official manufacturer information.",
            "checked_at": "2026-12-30",
            "key_result": "KAMITEKA has a Nanxing-branded microsite and advertises Baltic installation, service, repair and spare parts. RM Srl's Nanxing page claims official distributor status for Lithuania, Greece and Serbia. Neither appointment is independently confirmed by the manufacturer in the public sources reviewed.",
            "competitive_relevance": "Potential overlap in Lithuania and the Baltic market. It is not yet possible to conclude that KAMITEKA and RM are competing authorized dealers, that either has exclusivity, or that a conflict exists.",
            "scope_discrepancy": "RM's Nanxing page gives a specific territory of Greece/Serbia/Lithuania but also uses broad 'Italy & Europe' distributor wording. Treat the specific territory statement as RM's claim, not as a verified exclusive territory.",
            "verification_needed": "Ask Nanxing to confirm whether KAMITEKA and RM Srl are authorized distributors, subdealers, resellers or service partners; the covered countries, product lines, appointment dates, exclusivity and any supply/service arrangement between the two.",
            "limitations": "Nanxing's public website describes a global network but the pages reviewed do not publish a complete dealer directory or name KAMITEKA/RM for Lithuania. KAMITEKA and RM statements are self-published.",
            "deduplication_instruction": "Nanxing channel cross-check recorded. Do not repeat the same basic brand/site lookup unless Nanxing responds or new primary-source evidence appears."
        },
        "sources": [
            {"name": "Nanxing official overseas website", "ok": True, "url": "https://www.nanxingmac.com/", "results": [findings[2]]},
            {"name": "Nanxing official company/about page", "ok": True, "url": "https://www.nanxingmac.com/about_99.html", "results": [findings[2]]},
            {"name": "RM Srl Nanxing-specific page", "ok": True, "url": "https://www.rmsrl.eu/en/pages/nanxing", "results": [findings[0]]},
            {"name": "KAMITEKA Nanxing microsite", "ok": True, "url": "https://nanxing.kamiteka.eu/", "results": [findings[1]]},
            {"name": "KAMITEKA Nanxing services page", "ok": True, "url": "https://nanxing.kamiteka.eu/services", "results": [findings[1]]}
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Confirm Nanxing's official Baltic channel appointments",
            "description": "Use Nanxing's official overseas contact route to request written confirmation of KAMITEKA's and RM Srl's status, countries, product groups, validity dates, exclusivity and whether the companies have a direct supply, subdealer or service relationship. Do not classify either company as an authorized dealer solely from its own website claims.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
