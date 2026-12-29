"""Five-brand partner claims cross-check against manufacturer primary sources."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_five_brand_partner_primary_source_crosscheck_20261230-v1"


def load_kamiteka_five_brand_partner_primary_source_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    def finding(name, entity_type, role, url, excerpt, confidence, verification, relationship):
        return {
            "name": name, "entity_type": entity_type, "role": role,
            "url": url, "excerpt": excerpt, "confidence": confidence,
            "verification_status": verification, "relationship_type": relationship
        }

    sources = [
        {
            "name": "KAMITEKA homepage — Our partners block",
            "ok": True,
            "url": "https://kamiteka.eu/",
            "results": [
                finding(
                    "KAMITEKA — homepage partner-brand presentation (Thunder Laser, TIGEMMA, LeMans, Özgenç Makina, KIMLA)",
                    "company_partner_claim",
                    "KAMITEKA's homepage contains an 'Our partners' block and presents the five named brands/logos. This is a direct company-published representation that these brands are partners. It is not, by itself, independent confirmation from each manufacturer. The exact visual assets and labels should be preserved as a company claim unless separately corroborated by the brand owner.",
                    "https://kamiteka.eu/",
                    "Homepage section heading: 'Our partners'. Brand names identified by user from the displayed partner-logo block: Thunder Laser, TIGEMMA, LeMans, Özgenç Makina and KIMLA.",
                    "high", "company_published_partner_claim", "company_claimed_partner_relationship"
                )
            ]
        },
        {
            "name": "Thunder Laser Europe — current official country contact directory",
            "ok": True,
            "url": "https://eu.thunderlaser.com/contact-us/",
            "results": [
                finding(
                    "MB KAMITEKA — Thunder Laser manufacturer-listed Lithuania channel",
                    "manufacturer_confirmed_country_partner",
                    "Thunder Laser Europe's own country contact page lists MAZOJI BENDRIJA KAMITEKA under Lithuania with Vilties 11 address, +370 633 33382, info@kamiteka.eu, contact Ivan Savickij and VAT LT100010424212. This is direct manufacturer-domain confirmation of a Lithuania-specific sales/contact channel. The page does not state exclusivity, term, contractual form or any territory beyond Lithuania.",
                    "https://eu.thunderlaser.com/contact-us/",
                    "Lithuania — Company: MAZOJI BENDRIJA KAMITEKA; Phone +370 633 33382; Email info@kamiteka.eu; Contact Person Ivan Savickij; VAT LT100010424212.",
                    "high", "manufacturer_official_country_listing", "manufacturer_listed_country_partner"
                )
            ]
        },
        {
            "name": "LeMans — official manufacturer-domain contact directory and brochure",
            "ok": True,
            "url": "https://lemans-cnc.com/contact/",
            "results": [
                finding(
                    "KAMITEKA — LeMans manufacturer-domain country contact / commercial channel",
                    "manufacturer_confirmed_regional_contact_channel",
                    "LeMans's own contact page publishes KAMITEKA email/phone/address contacts for Czech Republic and Lithuania and lists KAMITEKA email contacts for Estonia, Latvia and UAE. Its manufacturer-domain 2024 brochure separately lists KAMITEKA sales contacts in Lithuania, Latvia, Estonia, Czech Republic and UAE. This is strong manufacturer-side evidence that KAMITEKA is LeMans's regional contact/sales channel. Neither page discloses exclusivity or a signed distribution agreement; UAE phone/address anomalies should be retained as data-quality caveats.",
                    "https://lemans-cnc.com/contact/",
                    "Current page: Czech Republic info@kamiteka.cz +420774176616; Lithuania info@kamiteka.eu +37060039776; Estonia and Latvia info@kamiteka.eu; UAE ivan@kamiteka.eu. Manufacturer brochure version 20240701 lists KAMITEKA sales contacts in LT/LV/EE/CZ/UAE.",
                    "high", "manufacturer_official_contact_directory_and_brochure", "manufacturer_listed_regional_sales_contact"
                )
            ]
        },
        {
            "name": "TIGEMMA — official product pages and public contact material",
            "ok": True,
            "url": "https://www.tigemma.cz/",
            "results": [
                finding(
                    "TIGEMMA — manufacturer identity and product range; KAMITEKA appointment not found in reviewed primary sources",
                    "manufacturer_identity_relationship_gap",
                    "TIGEMMA's official domain publishes its filtration and extraction product range and company identity. A manufacturer-hosted technical data sheet identifies TIGEMMA s.r.o., Bělotín 36, IČO 64088952 and direct manufacturer contacts. The reviewed public primary-source pages did not identify KAMITEKA as a dealer or partner. KAMITEKA's own homepage partner block and catalogue listings remain company-published claims/listings; do not mark a manufacturer-confirmed appointment until TIGEMMA confirms it or an official partner page names KAMITEKA.",
                    "https://www.tigemma.cz/",
                    "Manufacturer data sheet: TIGEMMA s.r.o., BĚLOTÍN 36, 753 64, ID No. 64088952; telephone +420 581 698 480; email tigemma@tigemma.cz. No KAMITEKA entry appears in the reviewed public material.",
                    "medium", "manufacturer_primary_source_reviewed_no_public_kamiteka_listing", "manufacturer_relationship_unverified"
                )
            ]
        },
        {
            "name": "Özgenç Makina — official dealer locator",
            "ok": True,
            "url": "https://ozgencmachine.com/contact",
            "results": [
                finding(
                    "Özgenç Makina — dealer locator available; KAMITEKA match not established",
                    "manufacturer_dealer_locator_review",
                    "Özgenç Makina's official contact page includes an 'Our Dealers' locator and identifies the manufacturer as M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti. The accessible page text exposes the manufacturer's own contact details but not a searchable dealer list naming KAMITEKA. Therefore the official locator is a lead for further map inspection or direct manufacturer confirmation, not evidence that KAMITEKA is or is not appointed.",
                    "https://ozgencmachine.com/contact",
                    "Official page heading 'Our Dealers'; displayed text shows Ozgenc Makina / M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti. at NOSAB 113. Sokak No:23, Nilüfer/Bursa, Turkey. No KAMITEKA entry in the accessible text.",
                    "medium", "manufacturer_official_locator_inconclusive", "manufacturer_relationship_unverified"
                )
            ]
        },
        {
            "name": "KIMLA — official contact page and KAMITEKA self-claim",
            "ok": True,
            "url": "https://www.kimla-cnc.com/contact",
            "results": [
                finding(
                    "KIMLA — manufacturer identity/contact channel; KAMITEKA authorization not independently verified",
                    "manufacturer_relationship_verification_gap",
                    "KIMLA's official contact page provides international sales, contracts, logistics and technical-support contacts, but the reviewed page does not name KAMITEKA. KAMITEKA's historical YouTube channel description explicitly self-identifies as an official distributor of KIMLA in the Baltic region, and the KAMITEKA homepage includes KIMLA in its partner-logo block. Those are company-side claims, not manufacturer-side confirmation. Obtain a current written confirmation or an official KIMLA dealer-directory entry before upgrading the relationship.",
                    "https://www.kimla-cnc.com/contact",
                    "KIMLA page lists international machine sales contact jjarzabek@kimla.pl and general sales kimla@kimla.pl; no KAMITEKA name appears in the reviewed text. KAMITEKA YouTube description says: 'We are offcial distributor of Kimla ... in Baltic region'.",
                    "medium", "manufacturer_contact_page_reviewed_no_match_company_self_claim_exists", "company_claimed_distribution_manufacturer_confirmation_pending"
                )
            ]
        },
        {
            "name": "KAMITEKA historical channel self-description — brand claims",
            "ok": True,
            "url": "https://www.youtube.com/channel/UCEbGLzU0zw86w2Sr7LEKRVw",
            "results": [
                finding(
                    "KAMITEKA — historical self-claim of official distribution for KIMLA, LeMans and Thunder Laser in the Baltic region",
                    "company_self_published_distribution_claim",
                    "The KAMITEKA YouTube channel description states that the company was an official distributor of Kimla, Volter, Lemans, Eckert, Thunderlaser and other brands in the Baltic region. This is direct evidence of KAMITEKA's own representation at the time the description was published, but not independent manufacturer confirmation. Current Thunder Laser and LeMans manufacturer-domain pages independently corroborate a Lithuania/regional contact channel; KIMLA remains pending direct manufacturer confirmation.",
                    "https://www.youtube.com/channel/UCEbGLzU0zw86w2Sr7LEKRVw",
                    "Channel description: 'We are offcial distributor of Kimla, Volter, Lemans, Eckert, Thunderlaser and other brands in Baltic region'.",
                    "medium", "historical_company_self_claim", "historical_company_claimed_distribution"
                )
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "Thunder Laser", "TIGEMMA", "LeMans", "Özgenç Makina", "KIMLA"],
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
        "selected_categories": ["partners", "products_brands", "manufacturer_relationships"],
        "summary": {
            "research_scope": "Primary-source cross-check of five partner brands shown on KAMITEKA homepage",
            "checked_at": "2026-12-30",
            "classification": "The homepage's 'Our partners' block is a company-published partner claim for all five brands. Manufacturer-side primary sources independently corroborate Thunder Laser's Lithuania channel and LeMans's KAMITEKA regional contact/sales channel. TIGEMMA's reviewed public manufacturer material identifies the manufacturer and products but does not publicly name KAMITEKA. Özgenç's official dealer locator is present but its accessible text does not reveal dealer names, so KAMITEKA's status remains unresolved. KIMLA's official contact page does not name KAMITEKA; an explicit historical KAMITEKA self-claim exists, but manufacturer confirmation remains pending. Lack of a public text match is not proof of no appointment.",
            "verification_tasks": [
                "Send TIGEMMA a written request to confirm KAMITEKA's current partner/reseller status, legal counterparty, territory, term and service obligations.",
                "Inspect Özgenç's interactive dealer map at country level and ask the manufacturer to confirm whether MB KAMITEKA or KAMITEKA CZ s.r.o. is listed/appointed for Lithuania, Latvia, Estonia or Czechia.",
                "Ask KIMLA international sales to confirm whether MB KAMITEKA / KAMITEKA CZ s.r.o. is or was an authorized dealer, and the dates and territory.",
                "Ask Thunder Laser to clarify whether the Lithuania entry is distributor, representative or contact, and whether any exclusivity applies.",
                "Ask LeMans to clarify the contractual nature and country scope of the published KAMITEKA contacts; verify UAE contact anomalies.",
                "Preserve the five-logo homepage block as a separate company claim, not as five manufacturer confirmations."
            ]
        },
        "sources": sources,
        "findings": [item for source in sources for item in source["results"]],
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm TIGEMMA partner appointment directly with manufacturer",
                "description": "Obtain manufacturer confirmation for MB KAMITEKA/KAMITEKA CZ s.r.o., territory, appointment type, validity and service obligations. Current public TIGEMMA primary-source material reviewed does not name KAMITEKA.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Resolve Özgenç Makina dealer-map entry",
                "description": "Inspect interactive official dealer locator for Lithuania, Latvia, Estonia and Czechia; obtain confirmation from Ozgenc Makina whether KAMITEKA or KAMITEKA CZ is an appointed dealer.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Confirm KIMLA distribution claim with manufacturer",
                "description": "KAMITEKA historical channel self-description claims official Baltic distribution; obtain current/historical manufacturer confirmation and scope from KIMLA international sales.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Clarify Thunder Laser and LeMans contractual territory",
                "description": "Confirm legal role, territory, validity, exclusivity and service obligations behind manufacturer-published country contacts.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
