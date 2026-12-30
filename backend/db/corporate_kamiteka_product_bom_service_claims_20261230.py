"""Persist KAMITEKA-published product BOM, service footprint and operational claims.
Company catalogue specifications are recorded as second-tier component dependencies,
not as direct KAMITEKA partnerships with component manufacturers.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_product_bom_service_claims_20261230-v1"


def load_kamiteka_product_bom_service_claims():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "LeMans GF — published component bill of materials (Raycus/IPG, Raytools/Precitec, FSCUT/CypCut, Panasonic, SMC, HIWIN/CSK)",
            "entity_type": "second_tier_component_dependency",
            "role": (
                "KAMITEKA's LeMans GF product page and its July 2024 catalogue identify component "
                "brands used in the machine: Raycus/IPG laser sources; Raytools or Precitec cutting "
                "heads; FSCUT/CypCut control; Panasonic servo motors; SMC pneumatic components; "
                "HIWIN/CSK rack and pinion/linear guide components. These are machine BOM/vendor "
                "references published by KAMITEKA, not evidence that KAMITEKA itself has direct "
                "distribution, service or strategic partnership agreements with these component makers. "
                "The exact bill of materials varies by power and machine configuration."
            ),
            "confidence": "high",
            "verification_status": "company_published_machine_specification_component_supplier_relationship_indirect_authorization_unverified",
            "relationship_type": "second_tier_oem_component_dependency",
            "url": "https://kamiteka.eu/sheet-fiber-laser/gf-series-lemans",
            "excerpt": "LeMans GF catalogue lists Raycus/IPG laser source; Raytools/Precitec cutting head; FSCUT/CypCut control; Panasonic servo motors; SMC pneumatic components; HIWIN/CSK rack and pinions and linear guides. Configuration depends on model/power."
        },
        {
            "name": "LeMans PRO — published component bill of materials (Raycus/IPG, Raytools/BOCI/Precitec, Yaskawa, FSCUT, CypNest/Lantek, SMC, Motovario, T-win, PEK, Hanli)",
            "entity_type": "second_tier_component_dependency",
            "role": (
                "KAMITEKA's LeMans PRO page lists Raycus/IPG laser sources; Raytools heads on lower "
                "power models, BOCI or Precitec options on higher-power models; Yaskawa servo motors; "
                "FSCUT CNC systems; CypNest or Lantek offline programming; SMC valves and pneumatics; "
                "Motovario reducers; T-win racks; PEK guides; and Hanli chillers. This is a product "
                "specification from KAMITEKA. It establishes component presence in the marketed "
                "machine configuration only, not a direct partnership between KAMITEKA and each "
                "component manufacturer. Some supplier-country labels in the supplied summary are "
                "inconsistent with the product page and should not be copied without separate checking."
            ),
            "confidence": "high",
            "verification_status": "company_published_machine_specification_component_supplier_relationship_indirect_authorization_unverified",
            "relationship_type": "second_tier_oem_component_dependency",
            "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-pro-series",
            "excerpt": "LeMans PRO specifications list RAYCUS/IPG, Raytools, BOCI/Precitec, Yaskawa, FSCUT, CypNest/Lantek, SMC, Motovario, T-win, PEK and Hanli across model configurations."
        },
        {
            "name": "LeMans GF Compact — model-specific current component configuration",
            "entity_type": "second_tier_component_dependency",
            "role": (
                "KAMITEKA's current LeMans GF Compact product page specifies Raycus RFL-C6000 6 kW "
                "source, Raytools BM06K autofocus head, Yaskawa servo motors, Motovario reducer, "
                "T-win rack and pinion, PEK linear guides, CypCut FSCUT4000E control, Schneider "
                "electrical components, SMC gas control and Hanli chiller. This model-specific list "
                "is preferable to treating every brand mentioned across the wider LeMans range as "
                "installed in every machine. It remains a company-published specification."
            ),
            "confidence": "high",
            "verification_status": "company_published_model_specific_bom_not_direct_component_partnership",
            "relationship_type": "second_tier_oem_component_dependency",
            "url": "https://kamiteka.eu/sheet-fiber-laser/lemans-gf-compact",
            "excerpt": "GF Compact LM3015GF Compact: RAYCUS RFL-C6000 6KW; RAYTOOLS BM06K; YASKAWA; MOTOVARIO; T-WIN; PEK; CYPCUT FSCUT4000E; SCHNEIDER; SMC; HANLI."
        },
        {
            "name": "KAMITEKA — claimed €120,000 spare-parts inventory",
            "entity_type": "company_operational_claim",
            "role": (
                "KAMITEKA's About Us page states that the company stocks €120,000 worth of spare "
                "parts in its warehouse. This is a direct company-published operational claim and "
                "may indicate working-capital and after-sales capability, but no inventory audit, "
                "warehouse list, dated valuation or independent confirmation was located in this "
                "research pass. Do not treat it as verified stock value."
            ),
            "confidence": "medium",
            "verification_status": "company_self_published_inventory_value_not_independently_audited",
            "relationship_type": "claimed_spare_parts_inventory_capacity",
            "url": "https://kamiteka.eu/about-us",
            "excerpt": "KAMITEKA About Us: 'our company stocks € 120 000 worth of spare parts in our warehouse.'"
        },
        {
            "name": "KAMITEKA CZ — Czech showroom and listed LeMans/VOLTER stock",
            "entity_type": "company_operational_footprint",
            "role": (
                "KAMITEKA CZ's showroom page advertises machine demonstrations and lists LeMans GF "
                "fiber laser, NOVA laser, VOLTER Series L CNC routers and LeMans handheld laser "
                "welding machines as in-stock/showroom offerings. The page gives the showroom "
                "address as Zengrova 131, 280 02 Kolín IV, while the contact section also lists "
                "Havelcova 70, Kolín III. VOLTER's factory address has separately been reported as "
                "Zengrova 131; this address overlap is an operational lead, not proof of ownership, "
                "tenancy or dealer appointment."
            ),
            "confidence": "high",
            "verification_status": "company_published_showroom_and_stock_claim_address_relationship_requires_clarification",
            "relationship_type": "regional_showroom_and_product_display_channel",
            "url": "https://kamiteka.cz/show_room",
            "excerpt": "Showroom page: address Zengrova 131, 280 02 Kolín IV; in-stock listings include LeMans GF, VOLTER Series L and LeMans handheld laser welding machine."
        },
        {
            "name": "KAMITEKA — regional sales, service and spare-parts coverage",
            "entity_type": "company_operational_footprint",
            "role": (
                "KAMITEKA's contacts page publishes country sales contacts for Lithuania, Latvia, "
                "Estonia and Czechia and service/spare-parts contact coverage for the Baltic states "
                "and Czechia. This documents the company's stated regional commercial and after-sales "
                "coverage. It does not by itself prove registered branches, local warehouses, service "
                "response times, staffing levels or contractual service-level agreements."
            ),
            "confidence": "high",
            "verification_status": "company_published_regional_contact_coverage_service_capacity_not_independently_verified",
            "relationship_type": "company_owned_sales_service_and_parts_coverage",
            "url": "https://kamiteka.eu/contacts",
            "excerpt": "KAMITEKA contacts page publishes country sales contacts and regional service/spare-parts contacts for the Baltic states and Czechia."
        }
    ]

    sources = []
    for finding in findings:
        sources.append({
            "name": finding["entity_type"],
            "ok": True,
            "url": finding["url"],
            "results": [{**finding, "source_type": finding["entity_type"]}],
        })

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "LeMans"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "jurisdiction": "LT",
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": [
            "second_tier_component_dependencies",
            "own_brand_oem_bom",
            "regional_service_footprint",
            "spare_parts_inventory_claims",
            "showroom_and_stock_claims",
        ],
        "summary": {
            "checked_at": "2026-12-30",
            "research_scope": "Capture product-level component BOM and company-published after-sales/operational claims without misclassifying component manufacturers as direct KAMITEKA partners.",
            "key_result": "LeMans GF, PRO and GF Compact pages expose a detailed second-tier component ecosystem. KAMITEKA also claims €120,000 spare-parts inventory and publishes regional sales/service contacts and a Czech showroom with LeMans/VOLTER offerings.",
            "important_classification": "Raycus, IPG, Raytools, Precitec, BOCI, Friendess/FSCUT/CypCut, Yaskawa, Panasonic, SMC, Motovario, T-win, PEK, HIWIN/CSK, Hanli, CypNest and Lantek are recorded as component/software dependencies named in KAMITEKA machine specifications. Their appearance does not establish direct KAMITEKA partnership, dealership or supply contracts.",
            "limitations": "The €120,000 inventory, service staffing, response-time SLA, 48-hour onsite visit, 3-day parts delivery and annual machine sales claims were not independently audited. SLA/staffing numbers are deliberately not entered as facts because a source URL and exact current public statement were not established in this pass.",
            "deduplication_instruction": "This BOM and operational-claims ingestion is complete. Do not repeat basic catalogue extraction; pursue manufacturer confirmation, OEM factory identification and customer-side installation evidence instead."
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Identify actual LeMans GF/PRO OEM factories and product-by-product legal manufacturers",
                "description": "Use serial plates, CE declarations, EU declarations of conformity, manuals, shipping documents and manufacturer confirmation to identify the Chinese OEM factory for each LeMans machine family. Distinguish brand owner, exporter, factory and component suppliers.",
                "priority": "high",
                "status": "open"
            },
            {
                "title": "Verify KAMITEKA spare-parts inventory and service capacity",
                "description": "Seek dated warehouse evidence, stock categories, service engineer headcount, service territory and documented SLA. Keep €120,000 inventory as a company claim until independently corroborated.",
                "priority": "medium",
                "status": "open"
            },
            {
                "title": "Clarify KAMITEKA CZ and VOLTER premises relationship",
                "description": "Confirm whether Zengrova 131 is a VOLTER factory, shared showroom, tenant/host arrangement or another commercial relationship. Do not infer dealer appointment from address overlap.",
                "priority": "high",
                "status": "open"
            }
        ]
    }
    return save_research_report(report)
