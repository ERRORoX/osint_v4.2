"""Persist the latest BOCHU channel-status cross-check for the KAMITEKA corporate dossier."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_bochu_channel_status_refresh_20261230-v1"


def load_kamiteka_bochu_channel_status_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "EuroWeld Group UAB — claimed official BOCHU partnership in Lithuania, Latvia and Estonia",
            "entity_type": "company",
            "role": (
                "EuroWeld Group's own website publication dated 1 September 2026 states that it is "
                "an official BOCHU partner in the Baltic States and offers BOCHU products and technical "
                "support. Its service page describes work on BOCHU BLT heads, while the TECH INDUSTRY "
                "2026 exhibitor catalogue repeats the official-partner claim. The exhibitor catalogue "
                "explicitly places responsibility for submitted information on the exhibitor, so these "
                "are mutually consistent but not independent BOCHU-side confirmation. The stated scope "
                "covers Lithuania, Latvia and Estonia and includes BLT heads, parts, software, repair and training."
            ),
            "confidence": "medium",
            "verification_status": "company_self_claim_repeated_in_exhibitor_catalogue_manufacturer_confirmation_pending",
            "relationship_type": "claimed_official_regional_partner_and_service_channel",
            "url": "https://en.euroweldgroup.lt/",
            "excerpt": "EUROWELD GROUP – Official BOCHU Partner in the Baltic States; company states that BOCHU products, service and technical support are available across Lithuania, Latvia and Estonia.",
        },
        {
            "name": "KAMITEKA — claimed BOCHU representative after direct cooperation",
            "entity_type": "company",
            "role": (
                "KAMITEKA's LinkedIn company page reposts a statement describing years of direct "
                "cooperation with BOCHU (FSCUT) and saying that Kamiteka has officially become an "
                "authorized BOCHU representative. The post describes technical support and spare-parts "
                "availability but does not define the legal entity, territory, product scope, appointment "
                "dates or exclusivity. This is a company-side claim, not manufacturer-side confirmation."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claim_authorization_scope_unverified",
            "relationship_type": "claimed_manufacturer_representation",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA reposts a statement: after years of direct cooperation with BOCHU (FSCUT), Kamiteka has officially become an authorized BOCHU representative.",
        },
        {
            "name": "KAMITEKA CZ — claimed BOCHU authorization for wear-parts sales in Czechia and Slovakia",
            "entity_type": "company",
            "role": (
                "The same KAMITEKA LinkedIn company page reposts a separate announcement that KAMITEKA CZ "
                "is authorized by BOCHU for wear-parts sales in the Czech Republic and Slovakia. This is "
                "a narrower stated scope than the general representative claim: wear parts, Czechia and "
                "Slovakia. It does not by itself establish any appointment for Lithuania, Latvia or Estonia."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claim_specific_scope_manufacturer_confirmation_pending",
            "relationship_type": "claimed_authorized_wear_parts_reseller",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA CZ is described as officially authorized by BOCHU for wear-parts sales in the Czech Republic and Slovakia.",
        },
        {
            "name": "BOCHU — official worldwide offices and sales contact",
            "entity_type": "company",
            "role": (
                "BOCHU's official contact page publishes its Shanghai sales contact and lists overseas "
                "offices in Brazil, India, Italy, South Korea, Turkey, the United States, Vietnam and "
                "South Africa. It does not list a Baltic or Czech/Slovak office on the page reviewed. "
                "This is only an office directory, not a complete distributor register; omission does "
                "not disprove either KAMITEKA's or EuroWeld's claimed appointment."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_contact_and_office_directory_reviewed_not_a_complete_dealer_list",
            "relationship_type": "manufacturer_confirmation_route",
            "url": "https://www.bochu.com/contactus_en/",
            "excerpt": "BOCHU publishes sales@bochu.com and overseas offices including Brazil, India, Italy, South Korea, Turkey, USA, Vietnam and South Africa; no Baltic or Czech/Slovak office is listed on this page.",
        },
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ", "BOCHU", "EuroWeld Group UAB"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["manufacturer_confirmation", "regional_partner_claims", "territory_and_product_scope"],
        "summary": {
            "research_scope": "Refresh BOCHU channel mapping using current KAMITEKA, EuroWeld Group and BOCHU public sources.",
            "checked_at": "2026-12-30",
            "key_result": "EuroWeld Group claims official BOCHU partnership in Lithuania, Latvia and Estonia. KAMITEKA separately claims BOCHU representative status; a more specific KAMITEKA CZ claim concerns wear-parts sales in Czechia and Slovakia. BOCHU's official contact page does not publish a Baltic or Czech/Slovak office, but is not a complete dealer register.",
            "competitive_relevance": "A potential Baltic channel overlap exists only if KAMITEKA's broad representative claim includes Lithuania, Latvia or Estonia. The KAMITEKA CZ wear-parts claim is for Czechia and Slovakia and should not be treated as evidence of Baltic rights. No exclusivity, direct conflict or termination of any prior appointment is established.",
            "evidence_quality": "The KAMITEKA and EuroWeld statements are self-published claims. The TECH INDUSTRY 2026 catalogue repeats EuroWeld's claim but says submitted content is the exhibitor's responsibility. Manufacturer-side confirmation from BOCHU is still required.",
            "verification_needed": "Ask BOCHU to confirm the exact legal entities, countries, products, channel roles (master distributor, authorized representative, reseller, wear-parts dealer, service partner), appointment dates and exclusivity for both KAMITEKA/KAMITEKA CZ and EuroWeld Group UAB.",
            "limitations": "The official BOCHU contact page lists overseas offices, not all distributors. Absence of a Baltic or Czech/Slovak office is not proof that no local partner exists. No direct BOCHU confirmation has been found in the sources reviewed.",
            "deduplication_instruction": "This refresh records the 2026 claims and distinct territorial scopes. Do not repeat basic BOCHU/KAMITEKA or BOCHU/EuroWeld searches unless BOCHU replies or new primary-source evidence appears."
        },
        "sources": [
            {"name": "EuroWeld Group official website publication", "ok": True, "url": "https://en.euroweldgroup.lt/", "results": [findings[0]]},
            {"name": "EuroWeld Group service page", "ok": True, "url": "https://en.euroweldgroup.lt/servisas", "results": [findings[0]]},
            {"name": "TECH INDUSTRY 2026 exhibitor catalogue", "ok": True, "url": "https://www.bt1.lv/ct2/eng/part.php?id=1686&subid=48709", "results": [findings[0]]},
            {"name": "KAMITEKA LinkedIn company page — reposted BOCHU announcements", "ok": True, "url": "https://lt.linkedin.com/company/kamiteka", "results": [findings[1], findings[2]]},
            {"name": "BOCHU official contact and worldwide offices", "ok": True, "url": "https://www.bochu.com/contactus_en/", "results": [findings[3]]},
            {"name": "KAMITEKA contacts — regional service and spare-parts footprint", "ok": True, "url": "https://kamiteka.eu/contacts", "results": [{
                "name": "KAMITEKA publishes Baltic and Czech service/spares coverage",
                "entity_type": "company",
                "role": "KAMITEKA's contacts page lists service and spare-parts channels for the Baltic States and Czechia. This supports its own operational footprint but does not establish BOCHU authorization in either territory.",
                "confidence": "high",
                "verification_status": "self_published_company_contact_information",
                "relationship_type": "regional_service_and_spare_parts_footprint",
                "url": "https://kamiteka.eu/contacts",
                "excerpt": "KAMITEKA publishes separate service and spare-parts contacts for the Baltic States and Czechia."
            }]}
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [{
            "title": "Obtain BOCHU manufacturer confirmation of KAMITEKA and EuroWeld channel appointments",
            "description": "Use BOCHU's official sales contact to confirm whether MB KAMITEKA, KAMITEKA CZ and EuroWeld Group UAB are authorized partners. Request exact legal entity, territory, product groups, channel role, appointment validity dates and exclusivity. Specifically clarify whether KAMITEKA has any Baltic rights, and whether KAMITEKA CZ's wear-parts authorization is limited to Czechia and Slovakia.",
            "priority": "high",
            "status": "open"
        }]
    }
    return save_research_report(report)
