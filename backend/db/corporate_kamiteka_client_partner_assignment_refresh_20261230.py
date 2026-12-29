"""Client-assignment partner network refresh for MB KAMITEKA (2026-12-30).
Separates manufacturer-side evidence, historical third-party evidence and KAMITEKA claims.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_client_partner_assignment_refresh_20261230-v1"


def load_kamiteka_client_partner_assignment_refresh():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Thunder Laser — manufacturer-listed MB KAMITEKA Lithuania contact",
            "entity_type": "manufacturer_confirmed_regional_channel",
            "role": "Thunder Laser Europe's official country contact directory identifies MAZOJI BENDRIJA KAMITEKA as its Lithuania contact and publishes the same VAT number LT100010424212 as KAMITEKA's legal profile, plus contact Ivan Savickij, phone and email. This is direct manufacturer-domain confirmation of a Lithuania-specific commercial/contact channel. It does not establish exclusivity, contractual form, duration or rights in other countries.",
            "url": "https://eu.thunderlaser.com/contact-us/",
            "excerpt": "Lithuania — Company: MAZOJI BENDRIJA KAMITEKA; Phone +370 633 33382; Email info@kamiteka.eu; Contact Person Ivan Savickij; VAT LT100010424212.",
            "confidence": "high",
            "verification_status": "manufacturer_official_country_listing",
            "relationship_type": "manufacturer_listed_lithuania_sales_contact"
        },
        {
            "name": "LeMans — manufacturer-domain regional contacts identify KAMITEKA",
            "entity_type": "manufacturer_domain_regional_sales_channel",
            "role": "LeMans's own contact page publishes KAMITEKA contact details for Czech Republic and Lithuania and lists KAMITEKA email contacts for Estonia and Latvia, plus a UAE contact. This is strong manufacturer-domain evidence of a regional sales/contact channel. Separately, KAMITEKA CEO has described LeMans as KAMITEKA's own machinery brand; therefore classify the relationship as an affiliated/own-brand commercial channel rather than an ordinary independent external partner. OEM factories and contractual structure remain undisclosed.",
            "url": "https://lemans-cnc.com/contact/",
            "excerpt": "Czech Republic: info@kamiteka.cz, +420774176616; Lithuania: info@kamiteka.eu, +37060039776; Estonia and Latvia: info@kamiteka.eu; UAE: ivan@kamiteka.eu.",
            "confidence": "high",
            "verification_status": "manufacturer_domain_regional_contact_directory",
            "relationship_type": "own_brand_regional_sales_and_service_channel"
        },
        {
            "name": "TIGEMMA — KAMITEKA product catalogue relationship; appointment not confirmed",
            "entity_type": "commercial_product_channel_unverified",
            "role": "KAMITEKA markets TIGEMMA TFD/TFS filtration units and TIGTOWER products. TIGEMMA's official domain identifies the Czech manufacturer and its product range, but the reviewed manufacturer pages do not name KAMITEKA as an appointed dealer. Evidence supports product/commercial association only; authorized reseller, integrator, customer or OEM supply role remains unresolved.",
            "url": "https://kamiteka.eu/filters/tigemma-tfd-filtration-units",
            "excerpt": "KAMITEKA catalogue contains dedicated TIGEMMA TFD, TFS and TIGTOWER product pages; TIGEMMA official corporate material identifies TIGEMMA, spol. s r.o., IČO 64088952. No public KAMITEKA appointment found in reviewed manufacturer pages.",
            "confidence": "medium",
            "verification_status": "company_catalogue_listing_manufacturer_appointment_unverified",
            "relationship_type": "product_resale_or_supply_relationship_unverified"
        },
        {
            "name": "Özgenç Makina — KAMITEKA product and installation evidence; dealer appointment unresolved",
            "entity_type": "commercial_product_and_project_channel_unverified",
            "role": "KAMITEKA lists Özgenç machines and its project register records an OMRM 113 profile-cutting machine installation in Latvia in October 2024. The manufacturer has an official interactive 'Our Dealers' locator, but the accessible text does not expose a country/dealer list naming KAMITEKA. Product/project evidence does not establish authorized dealer status.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "KAMITEKA project register: Özgenç Makina OMRM 113, Latvia, October 2024. Manufacturer contact page includes 'Our Dealers' interactive locator; accessible text does not show KAMITEKA.",
            "confidence": "medium",
            "verification_status": "company_project_evidence_manufacturer_locator_inconclusive",
            "relationship_type": "equipment_sales_or_installation_dealer_status_unverified"
        },
        {
            "name": "KIMLA — historical authorized representative claim independently published",
            "entity_type": "historical_third_party_authorization_evidence",
            "role": "Lithuanian industrial publication JUMSINFO described MB KAMITEKA as an authorized representative of KIMLA (Poland) in the Baltic States in a 2019 article. This is independent third-party historical corroboration, stronger than KAMITEKA's own marketing claim, but it does not prove that the appointment remains active in 2026. KIMLA's currently reviewed official contact page does not name KAMITEKA.",
            "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "excerpt": "MB „Kamiteka“ ... yra įgaliotasis Kimla (Lenkija) ... atstovas Baltijos šalyse. [MB Kamiteka is an authorized representative of Kimla (Poland) ... in the Baltic States.]",
            "confidence": "high",
            "verification_status": "historical_independent_authorized_representative_reference_current_status_unverified",
            "relationship_type": "historical_authorized_baltic_representative"
        },
        {
            "name": "KAMITEKA — current public project portfolio shows multi-brand equipment sales and installations",
            "entity_type": "company_published_project_portfolio",
            "role": "KAMITEKA's current project register states 408 projects across Lithuania, Latvia, Estonia and Czechia and lists equipment projects including LeMans, KIMLA, Özgenç Makina, Volter, Eckert, Hwacheon and other manufacturers. This is useful evidence of product distribution, installation or service activity, but the project register is company-published and does not by itself establish manufacturer authorization or the legal nature of each relationship.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "KAMITEKA states 408 projects in four countries (Lithuania, Latvia, Estonia and Czechia); visible examples include LeMans, KIMLA, Özgenç Makina, Volter, Eckert and Hwacheon equipment.",
            "confidence": "high",
            "verification_status": "current_company_published_project_portfolio",
            "relationship_type": "multi_brand_equipment_sales_installation_and_service"
        },
        {
            "name": "KAMITEKA — TECH INDUSTRY 2025 exhibitor catalogue brand/trademark list",
            "entity_type": "third_party_trade_fair_exhibitor_brand_listing",
            "role": "The TECH INDUSTRY 2025 organiser's exhibitor profile for KAMITEKA lists LeMans, Eckert, Transfluid, KIMLA and Thunderlaser as trademarks. This is independent evidence that KAMITEKA publicly represented these brands in its 2025 exhibitor profile, but the profile is not a manufacturer appointment record and should not be used alone to classify authorized partnership.",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
            "excerpt": "Trademarks: LeMans, Eckert, Transfluid, Kimla, Thunderlaser.",
            "confidence": "high",
            "verification_status": "third_party_event_catalogue_company_submitted_brand_listing",
            "relationship_type": "public_brand_representation_not_authorization"
        },
        {
            "name": "KAMITEKA — historical self-claim of distribution for KIMLA, VOLTER, LeMans, Eckert and Thunder Laser",
            "entity_type": "historical_company_self_claim",
            "role": "KAMITEKA's YouTube channel description states that the company was an official distributor of KIMLA, VOLTER, LeMans, Eckert and Thunder Laser in the Baltic region. This is a direct company self-claim with no stated effective dates; it should be retained as a claim, not manufacturer confirmation. Current manufacturer-side corroboration is stronger for Thunder Laser and LeMans; KIMLA remains historical pending current confirmation; VOLTER and Eckert require separate manufacturer verification.",
            "url": "https://www.youtube.com/channel/UCEbGLzU0zw86w2Sr7LEKRVw",
            "excerpt": "We are offcial distributor of Kimla, Volter, Lemans, Eckert, Thunderlaser and other brands in Baltic region.",
            "confidence": "medium",
            "verification_status": "historical_company_claim_no_current_manufacturer_confirmation",
            "relationship_type": "company_claimed_baltic_distribution"
        }
    ]

    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "KAMITEKA"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "registration_number": "304256548", "tax_id": "LT100010424212", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners", "brands", "manufacturer_relationships", "regional_sales_channels"],
        "summary": {
            "research_scope": "Client-requested partner network review using manufacturer pages, independent industry publication, trade-fair catalogue and KAMITEKA's current project register.",
            "checked_at": "2026-12-30",
            "classification": "The strongest current manufacturer-domain evidence identifies KAMITEKA as a Lithuania sales/contact channel for Thunder Laser and as a regional contact channel for LeMans. LeMans should be separately classified as a KAMITEKA own/house brand based on the CEO's statement. KIMLA has independent historical 2019 evidence of authorized Baltic representation, but current status is unverified. TIGEMMA and Özgenç have product/project evidence but no manufacturer appointment established in reviewed public sources. TECH INDUSTRY 2025 lists LeMans, Eckert, Transfluid, KIMLA and Thunderlaser as KAMITEKA trademarks; historical company self-claims also mention VOLTER and Eckert. Do not equate catalogue presence, installation, or company claims with current manufacturer authorization.",
            "verification_tasks": [
                "Ask Thunder Laser to confirm whether the Lithuania listing is a distributor, sales representative or contact channel, and confirm current validity and territory.",
                "Map LeMans product families to actual OEM factories and clarify the legal relationship between the LeMans brand and MB KAMITEKA.",
                "Ask TIGEMMA to confirm whether MB KAMITEKA or an affiliated entity is an authorized reseller, service partner, integrator or customer.",
                "Inspect Özgenç's interactive dealer map and request confirmation for MB KAMITEKA and KAMITEKA CZ s.r.o. by country.",
                "Ask KIMLA to confirm whether the 2019 Baltic appointment remains active, its legal counterparty, dates and scope.",
                "Verify current authorization for Eckert, Transfluid and VOLTER directly with each manufacturer; keep them as leads, not confirmed partners."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {"title": "Confirm current Thunder Laser appointment and territory", "description": "Obtain manufacturer confirmation of role, legal counterparty, current validity, territory, exclusivity if any, warranty and service obligations.", "priority": "high", "status": "pending"},
            {"title": "Map LeMans OEM manufacturers and brand ownership", "description": "Identify actual factories by model/series and document whether LeMans is KAMITEKA-owned, licensed or otherwise controlled; do not infer OEM identity from product appearance.", "priority": "high", "status": "pending"},
            {"title": "Confirm TIGEMMA relationship", "description": "Ask TIGEMMA to identify KAMITEKA's status: authorized reseller, service partner, integrator, customer or other.", "priority": "high", "status": "pending"},
            {"title": "Resolve Özgenç Makina dealer appointment", "description": "Inspect interactive dealer locator and obtain written manufacturer confirmation for each relevant KAMITEKA legal entity and country.", "priority": "high", "status": "pending"},
            {"title": "Confirm current KIMLA authorization", "description": "Verify whether the 2019 authorized Baltic representative relationship remains active, with dates, entity and territory.", "priority": "high", "status": "pending"},
            {"title": "Verify additional catalogue brands", "description": "Contact Eckert, Transfluid and VOLTER to verify current authorization and territory; treat TECH INDUSTRY catalogue and historical self-claims as leads only.", "priority": "medium", "status": "pending"}
        ]
    }
    return save_research_report(report)
