"""Persist KAMITEKA's own homepage partner claims separately from independent evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_homepage_partner_claims_20261230-v1"


def load_kamiteka_homepage_partner_claims():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    homepage = "https://kamiteka.eu/"
    claims = [
        {
            "brand": "Thunder Laser",
            "claim_excerpt": "Official KAMITEKA homepage contains the section heading 'Our partners'. The brand identity is based on the logo visibly displayed in that section, as identified in the client's visual review.",
            "independent_status": "Manufacturer's European contact directory lists MB KAMITEKA as Lithuania contact; the listing does not by itself establish exclusivity, contract form, duration or rights outside Lithuania.",
            "secondary_url": "https://eu.thunderlaser.com/contact-us/",
            "secondary_excerpt": "Lithuania — Company: MAZOJI BENDRIJA KAMITEKA; Phone +370 633 33382; Email info@kamiteka.eu; VAT LT100010424212.",
            "secondary_type": "manufacturer_country_contact_listing",
            "secondary_status": "manufacturer_country_contact_listing",
            "relationship_type": "manufacturer_listed_lithuania_sales_contact",
            "confidence": "high",
        },
        {
            "brand": "TIGEMMA",
            "claim_excerpt": "Official KAMITEKA homepage contains the section heading 'Our partners'. The brand identity is based on the logo visibly displayed in that section, as identified in the client's visual review.",
            "independent_status": "KAMITEKA product catalogue relationship is visible; no manufacturer-side appointment of KAMITEKA was established in the reviewed TIGEMMA pages.",
            "secondary_url": "https://kamiteka.eu/filters/tigemma-tfd-filtration-units",
            "secondary_excerpt": "KAMITEKA catalogue lists TIGEMMA TFD/TFS filtration units and TIGTOWER products. This supports a product/commercial association, not an authorized dealer appointment.",
            "secondary_type": "company_catalogue_product_listing",
            "secondary_status": "company_catalogue_listing_manufacturer_appointment_unverified",
            "relationship_type": "product_resale_or_supply_relationship_unverified",
            "confidence": "medium",
        },
        {
            "brand": "LeMans",
            "claim_excerpt": "Official KAMITEKA homepage contains the section heading 'Our partners'. The brand identity is based on the logo visibly displayed in that section, as identified in the client's visual review.",
            "independent_status": "LeMans domain publishes KAMITEKA regional contact details. Separate KAMITEKA management statement describes LeMans as KAMITEKA's own machinery brand; classify as own-brand commercial channel, not independent external manufacturer partnership.",
            "secondary_url": "https://lemans-cnc.com/contact/",
            "secondary_excerpt": "LeMans contact page publishes KAMITEKA contact details for Czech Republic and Lithuania and KAMITEKA email contacts for Estonia and Latvia.",
            "secondary_type": "manufacturer_domain_regional_contact_directory",
            "secondary_status": "manufacturer_domain_regional_contact_listing",
            "relationship_type": "own_brand_regional_sales_and_service_channel",
            "confidence": "high",
        },
        {
            "brand": "Özgenç Makina",
            "claim_excerpt": "Official KAMITEKA homepage contains the section heading 'Our partners'. The brand identity is based on the logo visibly displayed in that section, as identified in the client's visual review.",
            "independent_status": "KAMITEKA product/project evidence exists, including an OMRM 113 installation in Latvia (October 2024). Manufacturer's interactive dealer locator has not yielded a readable public listing confirming KAMITEKA.",
            "secondary_url": "https://kamiteka.eu/projects",
            "secondary_excerpt": "KAMITEKA project register records an Özgenç Makina OMRM 113 profile-cutting machine installation in Latvia, October 2024. This proves a company-published project reference, not dealer authorization.",
            "secondary_type": "company_published_project_reference",
            "secondary_status": "company_project_evidence_manufacturer_locator_inconclusive",
            "relationship_type": "equipment_sales_or_installation_dealer_status_unverified",
            "confidence": "medium",
        },
        {
            "brand": "KIMLA",
            "claim_excerpt": "Official KAMITEKA homepage contains the section heading 'Our partners'. The brand identity is based on the logo visibly displayed in that section, as identified in the client's visual review.",
            "independent_status": "Independent 2019 industry publication described MB KAMITEKA as KIMLA's authorized representative in the Baltic States. Current validity in 2026 has not been confirmed.",
            "secondary_url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "secondary_excerpt": "JUMSINFO (2019): MB „Kamiteka“ ... yra įgaliotasis Kimla (Lenkija) ... atstovas Baltijos šalyse. [MB Kamiteka is an authorized representative of Kimla (Poland) in the Baltic States.]",
            "secondary_type": "independent_historical_authorization_reference",
            "secondary_status": "historical_independent_authorized_representative_reference_current_status_unverified",
            "relationship_type": "historical_authorized_baltic_representative",
            "confidence": "high",
        },
    ]

    findings = []
    for item in claims:
        common = {
            "name": item["brand"],
            "entity_type": "partner_brand",
            "confidence": item["confidence"],
        }
        findings.append({
            **common,
            "role": "KAMITEKA publicly identifies this brand in its homepage 'Our partners' section. This is a company-declared partner claim, not by itself manufacturer confirmation of an authorized dealership.",
            "url": homepage,
            "excerpt": item["claim_excerpt"],
            "verification_status": "company_claimed_partner",
            "source_type": "company_website_partner_section",
            "verification_basis": "company_self_declaration",
            "company_claim_status": "listed_in_our_partners",
            "manufacturer_verification_status": item["independent_status"],
            "relationship_type": "company_declared_partner",
            "observation_method": "homepage_section_heading plus client visual identification of displayed brand logo",
        })
        findings.append({
            **common,
            "role": item["independent_status"],
            "url": item["secondary_url"],
            "excerpt": item["secondary_excerpt"],
            "verification_status": item["secondary_status"],
            "source_type": item["secondary_type"],
            "verification_basis": "independent_or_secondary_source_review",
            "company_claim_status": "listed_in_our_partners",
            "manufacturer_verification_status": item["independent_status"],
            "relationship_type": item["relationship_type"],
        })

    sources = []
    for finding in findings:
        sources.append({
            "name": finding["source_type"],
            "ok": True,
            "url": finding["url"],
            "results": [finding],
        })

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "KAMITEKA"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT",
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partners",
        "selected_categories": ["partners", "homepage_partner_claims", "manufacturer_relationships"],
        "summary": {
            "research_scope": "Separate capture of five brands displayed in KAMITEKA's homepage 'Our partners' section from manufacturer-side and independent historical evidence.",
            "checked_at": "2026-12-30",
            "methodology": "The homepage section is recorded as KAMITEKA's own public partner declaration. The five brand names were identified from the visible logos in the client's visual review; text extraction confirms the section heading but does not expose image alt text. Secondary evidence is stored separately and must not be conflated with the company claim.",
            "classification": {
                "Thunder Laser": "Company-declared partner; manufacturer-domain source lists KAMITEKA as Lithuania contact, without establishing the full legal scope of a dealership.",
                "TIGEMMA": "Company-declared partner; KAMITEKA catalogue relationship, manufacturer appointment not established.",
                "LeMans": "Company-declared partner; LeMans domain lists KAMITEKA regional contacts; separately classified as KAMITEKA own-brand channel.",
                "Özgenç Makina": "Company-declared partner; project evidence exists, dealer appointment unresolved.",
                "KIMLA": "Company-declared partner; independent historical authorized-representative evidence from 2019; current status unresolved."
            },
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm current manufacturer-side status for the five homepage partner brands",
                "description": "Request written confirmation from each manufacturer, identifying the KAMITEKA legal entity, territory, product scope, effective dates and whether the relationship is dealer, distributor, sales contact, service partner or own-brand/OEM.",
                "priority": "high",
                "status": "pending",
            }
        ],
    }
    return save_research_report(report)
