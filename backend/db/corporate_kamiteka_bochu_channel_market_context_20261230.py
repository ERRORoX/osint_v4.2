"""Persist additional BOCHU channel evidence and current KAMITEKA territory context."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_bochu_channel_market_context_20261230-v1"


def load_kamiteka_bochu_channel_market_context():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "EUROWELD GROUP — parallel self-published BOCHU partnership claim for Lithuania, Latvia and Estonia (October 2026)",
            "entity_type": "third_party_company_published_partner_claim",
            "role": "The TECH INDUSTRY 2026 exhibitor catalogue repeats EUROWELD GROUP's claim that it is an official BOCHU partner in the Baltic States and describes supply/service for BOCHU software, control systems, laser heads, repairs, spare parts and training. The catalogue says exhibitor-submitted information is the participant's responsibility; therefore this is corroboration that the claim was publicly presented, not independent manufacturer verification. Keep it as a parallel channel/territorial-context lead, not as a KAMITEKA partner.",
            "territory": "Lithuania, Latvia and Estonia",
            "period": "TECH INDUSTRY 2026 catalogue; accessed 2026-12-30",
            "source_type": "exhibition_catalogue_repeating_exhibitor_claim",
            "confidence": "medium",
            "verification_status": "third_party_catalogue_repeats_exhibitor_claim_manufacturer_confirmation_pending",
            "relationship_type": "bochu_parallel_baltic_channel_claim",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1686&subid=48709",
            "excerpt": "The TECH INDUSTRY 2026 exhibitor catalogue describes EUROWELD GROUP as an official BOCHU partner in the Baltics and lists BOCHU software, control systems, laser heads, repairs, spare parts and training. The catalogue explicitly states that information was submitted by participants and they are responsible for its content."
        },
        {
            "name": "KAMITEKA — current public sales, service and spare-parts territory",
            "entity_type": "company_published_operational_territory",
            "role": "KAMITEKA's current contacts page lists sales coverage for Lithuania, Latvia, Estonia and the Czech Republic; service and spare-parts channels are separately shown for the Baltic States and Czechia. This establishes KAMITEKA's publicly stated operating footprint relevant to the BOCHU channel comparison, but does not itself prove BOCHU authorization in each country or any relationship between KAMITEKA and EUROWELD GROUP.",
            "territory": "Lithuania, Latvia, Estonia and Czech Republic; service/parts channels separated into Baltic States and Czechia",
            "period": "Current contacts page accessed 2026-12-30",
            "source_type": "company_official_contacts_page",
            "confidence": "high",
            "verification_status": "company_published_operational_territory",
            "relationship_type": "kamiteka_operational_territory_context",
            "url": "https://kamiteka.eu/contacts",
            "excerpt": "KAMITEKA's contacts page lists country sales contacts for Latvia, Lithuania, Estonia and Czech Republic, and separate service and spare-parts contacts for the Baltic States and Czechia. The page identifies the Vilnius office and Czech office."
        }
    ]
    sources = [
        {
            "name": "TECH INDUSTRY 2026 — EUROWELD GROUP exhibitor catalogue",
            "ok": True,
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1686&subid=48709",
            "results": [findings[0]]
        },
        {
            "name": "KAMITEKA — official contacts and country coverage",
            "ok": True,
            "url": "https://kamiteka.eu/contacts",
            "results": [findings[1]]
        }
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ", "BOCHU", "EUROWELD GROUP UAB", "FSCUT"],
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
        "selected_categories": ["partners", "market_channels", "territory_scope"],
        "started_at": "2026-12-30T00:00:00+00:00",
        "summary": {
            "research_scope": "Additional BOCHU parallel-channel evidence and current KAMITEKA operating-territory context",
            "checked_at": "2026-12-30",
            "classification": "The TECH INDUSTRY 2026 catalogue repeats EUROWELD GROUP's own claim to official BOCHU partnership in Lithuania, Latvia and Estonia; the catalogue discloses that exhibitor information is participant-supplied. KAMITEKA's current contacts page independently documents its own sales and service footprint across the Baltic States and Czechia. These records establish overlapping publicly stated geographic activity and a parallel BOCHU channel claim, but do not establish that KAMITEKA and EUROWELD GROUP are connected, that either appointment is exclusive, or that BOCHU has confirmed the claims.",
            "limitations": [
                "The TECH INDUSTRY catalogue is not a BOCHU manufacturer appointment record; its BOCHU partnership description is participant-supplied.",
                "KAMITEKA's country contacts do not by themselves prove BOCHU authorization in each country.",
                "Geographic overlap does not prove a conflict, exclusivity breach, or direct relationship between KAMITEKA and EUROWELD GROUP.",
                "Manufacturer-side confirmation of contracting legal entities, countries, product scope, exclusivity and effective dates remains outstanding."
            ],
            "next_research_step": "Obtain direct written confirmation from BOCHU for KAMITEKA and EUROWELD GROUP separately, specifying legal entity, countries, product categories (wear parts, cutting heads, controllers, software, service), exclusivity and validity dates."
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm BOCHU channel appointments and territorial/product scope",
                "description": "Ask BOCHU to confirm the exact appointment held by MB KAMITEKA and KAMITEKA CZ, and separately the EUROWELD GROUP appointment; record countries, products, exclusivity and effective dates.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
