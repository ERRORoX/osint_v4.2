"""Manufacturer-directory and brand-relationship refresh for MB KAMITEKA.
Only partner-network evidence is persisted. Absence from a public directory is
recorded as an unresolved verification gap, never as proof of no relationship.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_manufacturer_directory_brand_relationship_refresh_20261230-v1"


def load_kamiteka_manufacturer_directory_brand_relationship_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "Transfluid — official international sales network",
            "ok": True,
            "url": "https://www.transfluid.eu/en/sales-network/",
            "results": [{
                "name": "Transfluid — Baltic and Czech channel directory cross-check",
                "entity_type": "manufacturer_directory_relationship_gap",
                "role": "Transfluid's official sales-network page lists Tapimer Oy for Estonia, Finland, Latvia and Lithuania, and Tespo Engineering s.r.o. for the Czech Republic. KAMITEKA is not named in the accessible published entries reviewed. This identifies the published regional channel and a lead for clarification; it does not prove that KAMITEKA has no separate project, reseller or sub-distributor arrangement.",
                "confidence": "high",
                "verification_status": "manufacturer_official_sales_network_reviewed_other_named_regional_channels_kamiteka_not_listed",
                "relationship_type": "manufacturer_directory_crosscheck",
                "url": "https://www.transfluid.eu/en/sales-network/",
                "excerpt": "Official Transfluid sales network: Tapimer Oy — Industrial, Marine — Estonia, Finland, Latvia, Lithuania; Tespo Engineering S.R.O. — Industrial — Czech Republic. KAMITEKA is not named in the accessible entries reviewed."
            }]
        },
        {
            "name": "Eckert — official distributor information and contacts",
            "ok": True,
            "url": "https://eckert-cutting.com/about-us/distributors",
            "results": [{
                "name": "Eckert — distributor network exists; KAMITEKA appointment remains unverified",
                "entity_type": "manufacturer_distributor_network_review",
                "role": "Eckert's official website describes an international distributor network spanning more than 20 European countries, but the reviewed public page does not expose a country-by-country list naming KAMITEKA. The official contact page identifies Eckert AS Sp. z o.o. in Legnica, Poland and provides direct sales contacts. KAMITEKA's inclusion of Eckert in its 2025 trade-fair trademark list and project portfolio remains commercial/project evidence, not proof of an appointment.",
                "confidence": "medium",
                "verification_status": "manufacturer_network_confirmed_country_listing_not_publicly_resolved",
                "relationship_type": "manufacturer_distributor_network_verification_gap",
                "url": "https://eckert-cutting.com/about-us/distributors",
                "excerpt": "Eckert official page: distributor network active across Europe, including more than 20 countries; public page reviewed does not name KAMITEKA. Official sales contact is published on Eckert contact page."
            }]
        },
        {
            "name": "Özgenç Makina — official dealer locator",
            "ok": True,
            "url": "https://ozgencmachine.com/contact",
            "results": [{
                "name": "Özgenç Makina — dealer locator is interactive; KAMITEKA status unresolved",
                "entity_type": "manufacturer_dealer_locator_verification_gap",
                "role": "Özgenç's official contact page explicitly labels an interactive map 'Our Dealers' and says pins identify the countries where the manufacturer is represented. The accessible page text does not reveal the underlying pin list or dealer names, so KAMITEKA cannot be confirmed or ruled out from the text extraction. KAMITEKA's product pages and October 2024 OMRM project support product marketing and a company-published installation claim only.",
                "confidence": "medium",
                "verification_status": "manufacturer_official_interactive_dealer_locator_requires_map_inspection_or_direct_confirmation",
                "relationship_type": "manufacturer_dealer_locator_review",
                "url": "https://ozgencmachine.com/contact",
                "excerpt": "Official Özgenç contact page: 'Our Dealers' — 'Hover or tap a pin to see the country where Özgenç Makina is represented.' Accessible text does not expose the country pin list or name KAMITEKA."
            }]
        },
        {
            "name": "VOLTER — manufacturer contacts and KAMITEKA Czech showroom",
            "ok": True,
            "url": "https://volter.com/contact",
            "results": [{
                "name": "VOLTER and KAMITEKA CZ — shared Kolín address, operational association lead",
                "entity_type": "shared_location_relationship_lead",
                "role": "VOLTER's official contact page lists its factory and international sales/service address at Zengrova 131, 280 02 Kolín IV. KAMITEKA CZ's showroom page also gives Zengrova 131, 280 02 Kolín IV, while its sales office contact page separately gives Havelcova 70. The shared Zengrova address is a concrete co-location/operational association lead. It does not establish common ownership, control, exclusivity or a distribution agreement. KAMITEKA's historical channel description separately claimed VOLTER distribution in the Baltic region.",
                "confidence": "medium",
                "verification_status": "shared_manufacturer_and_reseller_address_observed_corporate_relationship_unverified",
                "relationship_type": "shared_address_or_operational_association",
                "url": "https://volter.com/contact",
                "excerpt": "VOLTER official contact: Zengrova 131, 280 02 Kolín IV, Czech Republic. KAMITEKA CZ showroom page: Zengrova 131, 280 02 Kolín IV. Shared address alone does not prove ownership or appointment."
            }]
        },
        {
            "name": "KIMLA — official manufacturer company and sales channels",
            "ok": True,
            "url": "https://kimla.pl/en/company",
            "results": [{
                "name": "KIMLA — manufacturer identity verified; KAMITEKA current authorization not confirmed",
                "entity_type": "manufacturer_relationship_verification_gap",
                "role": "KIMLA's official website identifies the company as a Polish CNC machine designer and manufacturer and publishes its own international sales contacts. The reviewed official company/contact pages do not name KAMITEKA. This does not disprove a private or historical appointment. The independent JUMSINFO 2019 article remains historical evidence that KAMITEKA was described as an authorized representative of KIMLA in the Baltic States; current scope and validity require direct confirmation.",
                "confidence": "medium",
                "verification_status": "manufacturer_identity_and_sales_contacts_verified_current_kamiteka_appointment_not_publicly_confirmed_historical_independent_evidence_exists",
                "relationship_type": "historical_authorized_representative_current_status_pending",
                "url": "https://kimla.pl/en/company",
                "excerpt": "KIMLA official company page describes its own CNC machine design and manufacturing; official sales contact is published separately. KAMITEKA is not named in the reviewed pages. Historical independent JUMSINFO 2019 statement requires current manufacturer confirmation."
            }]
        },
        {
            "name": "TIGEMMA — official manufacturer contact directory",
            "ok": True,
            "url": "https://www.tigemma.cz/kontakty",
            "results": [{
                "name": "TIGEMMA — direct manufacturer contact route established; KAMITEKA appointment unverified",
                "entity_type": "manufacturer_relationship_verification_gap",
                "role": "TIGEMMA's official contact page identifies TIGEMMA, spol. s r.o. (IČO 64088952) and publishes its managing director, sales director, sales staff, service and purchasing contacts. No KAMITEKA appointment is stated on the reviewed contact page. This is a practical route for a written confirmation request, not proof that no reseller relationship exists.",
                "confidence": "medium",
                "verification_status": "manufacturer_official_contact_page_reviewed_kamiteka_not_named",
                "relationship_type": "manufacturer_relationship_unverified",
                "url": "https://www.tigemma.cz/kontakty",
                "excerpt": "TIGEMMA official contacts: TIGEMMA, spol. s.r.o.; IČO 64088952; sales director Tomáš Petřek; obchod@tigemma.cz; service contact servis@tigemma.cz. No KAMITEKA appointment appears in the reviewed page."
            }]
        },
        {
            "name": "Warcom — official manufacturer contact page",
            "ok": True,
            "url": "https://warcom.it/contatti/",
            "results": [{
                "name": "Warcom — manufacturer identity and direct international contact; current KAMITEKA appointment unverified",
                "entity_type": "manufacturer_relationship_verification_gap",
                "role": "Warcom's official contact page identifies Warcom S.r.l. in Adro, Italy and publishes an international inquiries address. The reviewed public contact page does not name KAMITEKA. An independent JUMSINFO 2019 article historically described KAMITEKA as an authorized representative of Warcom in the Baltic States. Current authorization, territory and validity remain unconfirmed.",
                "confidence": "medium",
                "verification_status": "manufacturer_official_contact_page_reviewed_current_kamiteka_appointment_not_publicly_confirmed_historical_independent_evidence_exists",
                "relationship_type": "historical_authorized_representative_current_status_pending",
                "url": "https://warcom.it/contatti/",
                "excerpt": "Warcom official contact page identifies Warcom S.r.l., Via E. Fermi 3, 25030 Adro (BS), Italy and gives international inquiries contacts. KAMITEKA is not named on the reviewed page."
            }]
        },
        {
            "name": "KAMITEKA — current country sales and service coverage",
            "ok": True,
            "url": "https://kamiteka.eu/contacts",
            "results": [{
                "name": "KAMITEKA — own regional sales and service organization, not a list of external partners",
                "entity_type": "company_internal_regional_coverage",
                "role": "KAMITEKA's current contact page assigns sales managers to Latvia, Lithuania, Estonia and the Czech Republic, and publishes separate service and spare-parts channels for the Baltic States and Czechia. These are company-presented internal contact/coverage arrangements. They should not be represented as independent partner companies, subsidiaries or registered branches without separate evidence.",
                "confidence": "high",
                "verification_status": "company_current_contact_directory_published",
                "relationship_type": "internal_regional_sales_and_service_coverage",
                "url": "https://kamiteka.eu/contacts",
                "excerpt": "KAMITEKA contacts page lists sales managers by country (Latvia, Lithuania, Estonia, Czech Republic) and separate service/spare-parts channels for Baltic states and Czechia."
            }]
        },
        {
            "name": "LeMans — KAMITEKA CEO statement on own-brand and OEM model",
            "ok": True,
            "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
            "results": [{
                "name": "LeMans — KAMITEKA own machinery brand using multiple specialist OEM manufacturers",
                "entity_type": "kamiteka_own_brand_oem_model",
                "role": "KAMITEKA CEO Ivan Savickij describes LeMans as KAMITEKA's own machinery brand and says the company works with different specialized manufacturers in China, selecting products and grouping them under the LeMans product family. This means LeMans should be classified primarily as KAMITEKA's own brand/OEM sourcing model, not as an independent external partner. The post does not identify the underlying factories, legal manufacturers, production sites or model-by-model OEM relationships.",
                "confidence": "high",
                "verification_status": "company_ceo_public_statement_own_brand_oem_model_underlying_oems_not_identified",
                "relationship_type": "own_brand_and_oem_sourcing",
                "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
                "excerpt": "Ivan Savickij: 'our own machinery brand at Kamiteka'; says KAMITEKA works with different specialised manufacturers in China and brings selected solutions together under one LeMans product family."
            }]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "KAMITEKA"],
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
        "selected_categories": ["partners", "manufacturer_relationships", "own_brand_oem", "territory"],
        "summary": {
            "research_scope": "manufacturer_directory_and_brand_relationship_refresh",
            "checked_at": "2026-12-30",
            "classification": "New primary-source checks establish the published Transfluid regional channel (Tapimer for LT/LV/EE and Tespo for CZ) without proving that KAMITEKA has no separate agreement; Eckert confirms a broad European distributor network but its public page does not expose the country list; Özgenç has an interactive dealer locator whose pins are not exposed in text; VOLTER and KAMITEKA CZ share the Zengrova 131 Kolín address, an association lead only; official KIMLA, TIGEMMA and Warcom pages provide direct manufacturer contacts but do not publicly name KAMITEKA in reviewed pages; KAMITEKA CEO explicitly describes LeMans as KAMITEKA's own brand sourced from multiple specialist OEM manufacturers in China; current KAMITEKA regional sales/service contacts are company staff/coverage, not automatically external partners.",
            "manual_tasks": [
                "Ask KIMLA international sales to confirm whether MB KAMITEKA / KAMITEKA CZ s.r.o. is currently or historically appointed, the exact territory, role and validity dates.",
                "Ask TIGEMMA sales director Tomáš Petřek (tom as.petrek@tigemma.cz) or obchod@tigemma.cz to confirm whether KAMITEKA is an authorized reseller, service partner or customer; request territory and term.",
                "Ask Özgenç to identify the dealer-map pin for Lithuania/Latvia/Estonia and confirm whether MB KAMITEKA or KAMITEKA CZ is appointed; request role and territory.",
                "Ask Eckert to confirm whether KAMITEKA is among its European distributors and whether the relationship is current, historical, non-exclusive or project-based.",
                "Ask Transfluid whether KAMITEKA has any reseller/project relationship in the Baltics or Czechia; its public sales network currently names Tapimer Oy for LT/LV/EE and Tespo Engineering for CZ.",
                "Ask VOLTER whether KAMITEKA CZ's shared Zengrova 131 showroom address reflects a dealer, affiliate, service, showroom-host or other relationship; do not infer common ownership.",
                "Ask Warcom to confirm or deny the historical JUMSINFO 2019 Baltic authorized-representative claim and provide any current distributor.",
                "For LeMans, request model-by-model OEM factory identities and manufacturing locations from KAMITEKA; CEO statement alone does not identify factories."
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
