"""Persist the next BOCHU channel-verification step and official contact evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_bochu_official_channel_check_20261230-v1"


def load_kamiteka_bochu_official_channel_check():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "BOCHU — official worldwide contact page and listed overseas offices",
            "entity_type": "manufacturer_primary_source_contact_record",
            "role": "BOCHU's official contact page lists its Shanghai headquarters and overseas offices in Brazil, India, Italy, South Korea, Turkey, the USA, Vietnam and South Africa. It does not list a Baltic office on the page reviewed. This is a useful manufacturer-side contact/coverage reference, but omission from the office list does not prove that no distributor or commercial partner exists in the Baltic States.",
            "territory": "Worldwide office list; Baltic office not listed on the page reviewed",
            "period": "Accessed 2026-12-30",
            "source_type": "manufacturer_official_contact_page",
            "confidence": "high",
            "verification_status": "official_manufacturer_contact_page_reviewed_no_baltic_office_listed_not_evidence_of_no_distributor",
            "relationship_type": "manufacturer_contact_and_territory_verification_reference",
            "url": "https://www.bochu.com/contactus_en/",
            "excerpt": "BOCHU's official Contact Us page lists its headquarters in Shanghai and overseas offices in Brazil, India, Italy, South Korea, Turkey, the USA, Vietnam and South Africa; no Baltic office is listed in the page's office list."
        },
        {
            "name": "EUROWELD GROUP — own-site announcement of BOCHU partnership in the Baltic States",
            "entity_type": "company_published_partner_claim",
            "role": "EUROWELD GROUP's own website states that it entered an official partnership with Shanghai BOCHU Electronic Technology Co., Ltd. and offers BOCHU technologies, BLT heads, parts, repairs, software, installation, training and local support in Lithuania, Latvia and Estonia. This is a direct company statement, not independent confirmation from BOCHU. The TECH INDUSTRY 2026 catalogue separately repeats the claim but discloses exhibitor-submitted content.",
            "territory": "Lithuania, Latvia and Estonia",
            "period": "Published 2026-10-20; accessed 2026-12-30",
            "source_type": "counterparty_own_website_partner_announcement",
            "confidence": "medium",
            "verification_status": "counterparty_self_published_official_partner_claim_manufacturer_confirmation_pending",
            "relationship_type": "parallel_bochu_baltic_channel_claim",
            "url": "https://en.euroweldgroup.lt/post/bochu-partner-in-baltics",
            "excerpt": "EUROWELD GROUP states that it has entered into an official partnership with Shanghai BOCHU Electronic Technology Co., Ltd. and offers BOCHU technologies and local engineering support in Lithuania, Latvia and Estonia."
        }
    ]
    sources = [
        {"name": "BOCHU official Contact Us page", "ok": True, "url": "https://www.bochu.com/contactus_en/", "results": [findings[0]]},
        {"name": "EUROWELD GROUP own-site BOCHU partnership announcement", "ok": True, "url": "https://en.euroweldgroup.lt/post/bochu-partner-in-baltics", "results": [findings[1]]},
    ]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ", "BOCHU", "Shanghai BOCHU Electronic Technology Co., Ltd.", "EUROWELD GROUP UAB"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "registration_number": "304256548", "tax_id": "LT100010424212", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners", "manufacturer_confirmation", "territory_scope", "competitive_channels"],
        "started_at": "2026-12-30T00:00:00+00:00",
        "summary": {
            "research_scope": "BOCHU manufacturer contact-page review and EUROWELD GROUP own-site partnership claim",
            "checked_at": "2026-12-30",
            "classification": "The BOCHU official contact page lists overseas offices but no Baltic office; this does not establish absence of a distributor. EUROWELD GROUP's own site directly claims an official BOCHU partnership in Lithuania, Latvia and Estonia. This adds a second direct company-published claim alongside KAMITEKA's previously recorded claim, but neither claim is independently confirmed by BOCHU in the sources reviewed.",
            "limitations": [
                "No manufacturer-issued appointment letter or BOCHU partner directory entry for KAMITEKA or EUROWELD GROUP was located in this check.",
                "The absence of a Baltic office from BOCHU's office list does not prove that there is no local distributor.",
                "The EUROWELD GROUP announcement is self-published and is not independent manufacturer confirmation.",
                "Do not infer exclusivity, direct competition in every product category, or a contractual conflict from overlapping territory claims alone."
            ],
            "next_research_step": "Use BOCHU's official sales contact sales@bochu.com to request confirmation separately for MB KAMITEKA, KAMITEKA CZ and EUROWELD GROUP UAB, specifying legal entity, territory, product scope, exclusivity and validity dates. Also inspect any official dealer locator or public partner directory."
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Obtain manufacturer-side confirmation of BOCHU Baltic and Czech channel appointments",
            "description": "Confirm directly with BOCHU whether MB KAMITEKA, KAMITEKA CZ and EUROWELD GROUP UAB are appointed partners; request country coverage, product categories, exclusivity, effective dates and current validity. BOCHU official sales contact: sales@bochu.com.",
            "priority": "high",
            "status": "pending"
        }]
    }
    return save_research_report(report)
