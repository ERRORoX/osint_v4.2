"""Persist Transfluid regional confirmation route and current evidentiary status for KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_transfluid_manufacturer_confirmation_route_20261230-v1"


def load_kamiteka_transfluid_manufacturer_confirmation_route():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Transfluid North Europe BV — official regional manufacturer contact",
            "entity_type": "company",
            "role": (
                "Transfluid's official company page lists Transfluid North Europe BV in Houten, "
                "Netherlands, and publishes tfnortheurope@transfluid.eu as its contact. This is "
                "the most relevant manufacturer-side route to request written confirmation of "
                "KAMITEKA's status and the scope of any Baltic appointment. The page does not "
                "itself confirm a KAMITEKA appointment."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_contact_published",
            "relationship_type": "manufacturer_regional_contact",
            "url": "https://www.buy-transfluid.com/company/",
            "excerpt": "TRANSFLUID North Europe BV, Peppelkade 60, 3992 AK HOUTEN; E-mail: tfnortheurope@transfluid.eu.",
        },
        {
            "name": "Transfluid distributor network — Tapimer Oy covers Lithuania",
            "entity_type": "company",
            "role": (
                "The current official Transfluid sales-network page lists Tapimer Oy for "
                "Industrial and Marine products in Estonia, Finland, Latvia and Lithuania. "
                "KAMITEKA does not appear in the accessible published listing. This confirms "
                "Tapimer's listed territory, but does not rule out KAMITEKA as a subdealer, "
                "integrator or separate reseller and does not establish exclusivity."
            ),
            "confidence": "high",
            "verification_status": "manufacturer_official_sales_network_confirmed_kamiteka_not_listed",
            "relationship_type": "official_distributor_and_regional_channel_overlap",
            "url": "https://www.transfluid.eu/en/sales-network/",
            "excerpt": "Tapimer Oy — Industrial, Marine — Estonia, Finland, Latvia, Lithuania.",
        },
        {
            "name": "KAMITEKA — Transfluid product portfolio presence",
            "entity_type": "company",
            "role": (
                "KAMITEKA's current website lists Transfluid pipe-processing machines and "
                "dedicated T Cut, T Bend and T Form product pages. The TECH INDUSTRY 2025 "
                "exhibitor catalogue also lists Transfluid among KAMITEKA's trademarks. "
                "These sources support commercial portfolio presence, not manufacturer "
                "authorization or an exclusive distribution agreement."
            ),
            "confidence": "medium",
            "verification_status": "self_published_commercial_portfolio_and_trade_catalogue; authorization_unverified",
            "relationship_type": "commercial_product_portfolio",
            "url": "https://kamiteka.eu/products",
            "excerpt": "KAMITEKA product catalogue lists Transfluid T Bend, T Cut, T Form, T Form SRM, T Form UMR and T Form REB/SRM; TECH INDUSTRY 2025 lists Transfluid as a KAMITEKA trademark.",
        },
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Transfluid", "Tapimer Oy", "Transfluid North Europe BV"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["manufacturer_confirmation", "official_distributor_network", "commercial_relationships"],
        "summary": {
            "research_scope": "Establish a manufacturer-side route to verify KAMITEKA's exact Transfluid status.",
            "checked_at": "2026-12-30",
            "conclusion": "KAMITEKA's Transfluid commercial portfolio is evidenced, but official appointment remains unverified. Transfluid's current published sales network lists Tapimer Oy for Lithuania and the other Baltic/Nordic territories. Transfluid North Europe BV publishes a direct regional contact email.",
            "contact_route": "tfnortheurope@transfluid.eu — official contact for Transfluid North Europe BV, Houten, Netherlands.",
            "questions_for_manufacturer": [
                "Is MB KAMITEKA / KAMITEKA (Lithuania) currently authorized to sell Transfluid products?",
                "If yes, what is its exact status: distributor, subdealer, reseller, system integrator or independent purchaser?",
                "Which product groups are covered: industrial pipe-processing machines, marine products, or both?",
                "What territory and appointment validity dates apply?",
                "Is Tapimer Oy's published Estonia/Finland/Latvia/Lithuania territory exclusive, and how does KAMITEKA's sales activity relate to it?"
            ],
            "limitations": "No email was sent and no manufacturer reply has been received. Do not mark KAMITEKA as an authorized dealer until Transfluid confirms in writing. The listing of Tapimer does not by itself prove exclusivity or a direct competitive conflict.",
            "deduplication_instruction": "This manufacturer contact route and current sales-network check are recorded. Do not repeat the same directory lookup unless the manufacturer replies or the published network changes."
        },
        "sources": [
            {
                "name": "Transfluid official Sales Network",
                "ok": True,
                "url": "https://www.transfluid.eu/en/sales-network/",
                "results": [findings[1]]
            },
            {
                "name": "Transfluid official Company page — North Europe subsidiary contact",
                "ok": True,
                "url": "https://www.buy-transfluid.com/company/",
                "results": [findings[0]]
            },
            {
                "name": "KAMITEKA product catalogue",
                "ok": True,
                "url": "https://kamiteka.eu/products",
                "results": [findings[2]]
            },
            {
                "name": "KAMITEKA Contacts",
                "ok": True,
                "url": "https://kamiteka.eu/contacts",
                "results": [{
                    "name": "KAMITEKA publishes Baltic sales and service coverage",
                    "entity_type": "company",
                    "role": "KAMITEKA lists sales managers by country and service/spare-parts coverage for the Baltic states. This supports its own regional commercial/service footprint, but does not establish Transfluid authorization.",
                    "confidence": "high",
                    "verification_status": "self_published_company_contact_information",
                    "relationship_type": "regional_sales_and_service_footprint",
                    "url": "https://kamiteka.eu/contacts",
                    "excerpt": "KAMITEKA publishes country sales contacts for Lithuania, Latvia and Estonia, and Baltic states service and spare-parts contacts."
                }]
            },
            {
                "name": "TECH INDUSTRY 2025 exhibitor catalogue — KAMITEKA",
                "ok": True,
                "url": "https://www.bt1.lv/ct2/part.php?id=1647&subid=46064",
                "results": [findings[2]]
            }
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Obtain written manufacturer confirmation of KAMITEKA's Transfluid status",
            "description": "Contact Transfluid North Europe BV at tfnortheurope@transfluid.eu. Ask the manufacturer to confirm KAMITEKA's legal/commercial status, product groups, territory, validity dates and relationship to Tapimer Oy's published Baltic territory. Until written confirmation, classify KAMITEKA as commercial portfolio presence with authorization unverified.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
