"""Independent media and marketplace follow-up for KAMITEKA partner-network evidence."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_independent_media_and_channel_followup_20261230-v1"


def load_kamiteka_independent_media_and_channel_followup():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KIMLA and Warcom — independent 2019 authorized-representative reference",
            "entity_type": "independent_historical_authorization_reference",
            "role": "JUMSINFO's 2019 Lithuanian metalworking-industry article explicitly states that MB Kamiteka was the authorized representative of KIMLA (Poland) and Warcom (Italy) in the Baltic States. This is direct historical independent-publisher evidence of an authorized-representative claim for both manufacturers at that time. It does not establish that either appointment remains valid in 2026.",
            "confidence": "high",
            "verification_status": "historical_independent_authorized_representative_reference_current_status_unverified",
            "relationship_type": "historical_authorized_baltic_representative",
            "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "excerpt": "JUMSINFO (2019): MB „Kamiteka“ yra įgaliotasis Kimla (Lenkija) ir Warcom (Italija) atstovas Baltijos šalyse — MB Kamiteka is the authorized representative of Kimla and Warcom in the Baltic States."
        },
        {
            "name": "KAMITEKA — third-party job-board republication of official-representative claims",
            "entity_type": "third_party_republished_company_claim",
            "role": "A CVbankas job advertisement for MB Kamiteka states that the company is the official representative of KIMLA, VOLTER, LeMans, Eckert and other manufacturers in the Baltic region. The statement appears in an employer/company description on a third-party recruitment platform; it is useful as a dated, externally hosted republication of KAMITEKA's own claim, not independent manufacturer verification.",
            "confidence": "medium",
            "verification_status": "third_party_hosted_employer_claim_not_independent_manufacturer_confirmation",
            "relationship_type": "company_claim_republished_by_third_party",
            "url": "https://en.cvbankas.lt/verslo-asistentas-e-vilniuje/1-13659439?save_locale=1&translate_ads=1",
            "excerpt": "MB Kamiteka employer profile says: 'We are the official representatives of Kimla, Volter, Lemans, Eckert and other manufacturers in the Baltic region.'"
        },
        {
            "name": "Kayakocvib — third-party marketplace evidence of KAMITEKA sales activity",
            "entity_type": "third_party_marketplace_sales_evidence",
            "role": "A listing on Lithuanian marketplace Skelbiu.lt advertises new Kayakocvib vibration grinding/polishing equipment, states that machines are available for inspection and testing in Vilnius, and directs buyers to KAMITEKA's website. The seller-authored listing is independent platform evidence of a concrete local sales offer, not evidence of an authorized distributor appointment or direct manufacturer relationship.",
            "confidence": "medium",
            "verification_status": "third_party_marketplace_offer_observed_authorization_unverified",
            "relationship_type": "local_sales_offer_product_availability",
            "url": "https://www.skelbiu.lt/skelbimai/vibro-slifavimo-poliravimo-stakles-kayakocvib-61108756.html",
            "excerpt": "Marketplace listing for new Kayakocvib machines says units are available in Vilnius for inspection/testing and directs customers to kamiteka.eu; seller describes equipment as Turkish-manufactured."
        },
        {
            "name": "ABB Robotics — KAMITEKA product-page and brand-portfolio lead",
            "entity_type": "company_catalogue_brand_channel",
            "role": "KAMITEKA's catalogue includes ABB robots and a dedicated ABB SCARA robots page. The current public evidence reviewed supports that ABB equipment is marketed in KAMITEKA's portfolio, but no ABB partner-locator entry, authorized value-provider record or manufacturer appointment naming KAMITEKA was established. Do not classify KAMITEKA as an ABB authorized partner on this basis.",
            "confidence": "medium",
            "verification_status": "company_catalogue_listing_manufacturer_authorization_not_established",
            "relationship_type": "product_marketing_channel_authorization_unverified",
            "url": "https://kamiteka.eu/robots/abb-scara-robots",
            "excerpt": "KAMITEKA publishes an ABB SCARA robots product page and its product catalogue lists ABB as a brand with four products."
        },
        {
            "name": "Kayakocvib — KAMITEKA product and service channel",
            "entity_type": "company_catalogue_brand_channel",
            "role": "KAMITEKA publishes several Kayakocvib product pages (KSM, FPM and KVM series). Together with a third-party marketplace listing linking to KAMITEKA, this supports a real sales offer and product availability lead. The manufacturer-side distributor appointment remains unverified.",
            "confidence": "medium",
            "verification_status": "company_product_pages_and_marketplace_offer_manufacturer_authorization_unverified",
            "relationship_type": "product_sales_channel_authorization_unverified",
            "url": "https://kamiteka.eu/circular/kayakocvib-series-ksm",
            "excerpt": "KAMITEKA product page markets Kayakocvib KSM centrifugal disc finishing machines; third-party Skelbiu.lt offer identifies Kayakocvib equipment available for inspection in Vilnius."
        }
    ]

    sources = []
    for finding in findings:
        sources.append({
            "name": finding["entity_type"],
            "ok": True,
            "url": finding["url"],
            "results": [{
                **finding,
                "source_type": finding["entity_type"],
                "verification_basis": "independent_publication_or_third_party_platform",
            }],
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
        "selected_categories": ["partners", "historical_authorization", "marketplace_sales", "manufacturer_relationships"],
        "summary": {
            "research_scope": "Additional independent historical publication, third-party employer listing and marketplace evidence.",
            "checked_at": "2026-12-30",
            "methodology": "Independent publisher content is distinguished from company-supplied employer descriptions and seller-authored marketplace advertisements. Neither a job-board employer claim nor a marketplace offer is treated as manufacturer authorization.",
            "key_results": [
                "JUMSINFO 2019 independently described KAMITEKA as authorized representative of KIMLA and Warcom in the Baltic States; current validity is unknown.",
                "CVbankas republishes KAMITEKA's official-representative claim for KIMLA, VOLTER, LeMans and Eckert; this is a company claim hosted by a third party, not independent confirmation.",
                "A Lithuanian marketplace listing demonstrates a concrete Kayakocvib offer linked to KAMITEKA, but not dealer authorization.",
                "ABB and Kayakocvib are present in KAMITEKA's current catalogue; manufacturer-side appointment evidence was not found in the reviewed public material."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": []
    }
    return save_research_report(report)
