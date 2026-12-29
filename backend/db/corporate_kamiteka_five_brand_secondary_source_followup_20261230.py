"""Follow-up evidence for KIMLA, Özgenç Makina and TIGEMMA partner verification."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_five_brand_secondary_source_followup_20261230-v1"


def load_kamiteka_five_brand_secondary_source_followup():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KIMLA — historical independent trade-publication corroboration of KAMITEKA representation",
            "entity_type": "historical_partner_relationship_evidence",
            "role": "A Lithuanian industrial-sector article published by JUMSINFO in 2019 explicitly describes MB KAMITEKA as an authorized representative of Kimla (Poland) in the Baltic States. This is independent third-party corroboration of a historical KAMITEKA representation claim. It is not a statement hosted by KIMLA, does not establish that the appointment remains current in 2026, and does not specify exclusivity, contract term or exact legal scope. Preserve as historical/secondary-source evidence and seek confirmation from KIMLA international sales.",
            "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "excerpt": "MB „Kamiteka“ ... yra įgaliotasis Kimla (Lenkija) ... atstovas Baltijos šalyse. [MB Kamiteka is an authorized representative of Kimla (Poland) in the Baltic States.]",
            "confidence": "medium",
            "verification_status": "historical_independent_secondary_source_support",
            "relationship_type": "historical_authorized_representative_claim_secondary_source"
        },
        {
            "name": "Özgenç Makina — official dealer locator reviewed; KAMITEKA appointment remains unresolved",
            "entity_type": "manufacturer_dealer_locator_review",
            "role": "Özgenç Makina's official contact page identifies M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti. and presents an interactive section titled 'Our Dealers'. The text accessible in the public page lists only the manufacturer's own Bursa contact details and does not expose a country-by-country dealer result naming MB KAMITEKA or KAMITEKA CZ s.r.o. This is an inconclusive review, not evidence that KAMITEKA is absent from the dealer network. The official locator requires interactive map inspection or direct written confirmation.",
            "url": "https://ozgencmachine.com/contact",
            "excerpt": "Our Dealers — Hover or tap a pin to see the country where Özgenç Makina is represented. Displayed contact: M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti., NOSAB 113. Sokak No:23, Nilüfer/Bursa, Turkey.",
            "confidence": "medium",
            "verification_status": "manufacturer_official_dealer_locator_inconclusive",
            "relationship_type": "manufacturer_relationship_unverified"
        },
        {
            "name": "TIGEMMA — current official corporate and product pages reviewed; no public KAMITEKA appointment identified",
            "entity_type": "manufacturer_primary_source_relationship_gap",
            "role": "TIGEMMA's official website identifies it as a Czech manufacturer of industrial extraction and filtration equipment and provides its corporate contacts. The official contacts page identifies TIGEMMA spol. s r.o., IČO 64088952, Bělotín 36 and direct sales contacts. The reviewed public manufacturer pages and product sheets do not name KAMITEKA. KAMITEKA's own partner-logo block and catalogue listings therefore remain company-side claims/catalogue evidence pending direct confirmation. Absence from the reviewed pages is not proof of no commercial relationship.",
            "url": "https://www.tigemma.cz/kontakty",
            "excerpt": "TIGEMMA, spol. s.r.o.; IČO 64088952; Bělotín 36, 753 64; obchodní oddělení (sales department) contacts listed. No KAMITEKA reference in the reviewed public contacts page.",
            "confidence": "medium",
            "verification_status": "manufacturer_primary_source_reviewed_no_public_kamiteka_match",
            "relationship_type": "manufacturer_relationship_unverified"
        },
        {
            "name": "KAMITEKA — external trade-fair exhibitor catalogue lists KIMLA and Özgenç among trademarks",
            "entity_type": "third_party_trade_catalogue_brand_listing",
            "role": "The TECH INDUSTRY 2022 exhibitor catalogue lists KAMITEKA as a CNC dealer and integrator and lists KIMLA and Ozgenc Makine among its trademarks. This is third-party event-catalogue evidence that KAMITEKA publicly represented those brands in an exhibitor context at that time. It is not a manufacturer confirmation and does not independently establish authorized dealer status. It supports the existence of a historical commercial association/brand representation claim.",
            "url": "https://www.bt1.lv/ct/eng/part.php?id=1523&subid=36037",
            "excerpt": "Kamiteka — CNC dealer and integrator; Trademarks: LeMans; Kimla, Thunderlaser, Hwacheon, Transfluid; Volter; Ozgenc Makine; Warcom.",
            "confidence": "medium",
            "verification_status": "historical_third_party_exhibitor_catalogue_listing",
            "relationship_type": "historical_brand_representation_catalogue_listing"
        }
    ]

    sources = []
    for item in findings:
        sources.append({
            "name": item["name"],
            "ok": True,
            "url": item["url"],
            "results": [item]
        })

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "KIMLA", "Özgenç Makina", "TIGEMMA"],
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
            "research_scope": "Secondary-source and manufacturer-page follow-up for KIMLA, Özgenç Makina and TIGEMMA",
            "checked_at": "2026-12-30",
            "classification": "A 2019 Lithuanian industry publication independently describes MB KAMITEKA as an authorized Kimla representative in the Baltic States; this is historical secondary-source corroboration, not current manufacturer confirmation. A 2022 trade-fair exhibitor catalogue lists KIMLA and Ozgenc Makine among KAMITEKA trademarks, which corroborates historical brand representation but not authorization. Özgenç's official dealer locator remains inconclusive in text view. TIGEMMA's reviewed official contacts/product pages identify the manufacturer but do not publicly name KAMITEKA. Keep the three relationships distinct and unconfirmed as current manufacturer appointments until direct primary-source confirmation.",
            "verification_tasks": [
                "Ask KIMLA international sales to confirm whether MB KAMITEKA / KAMITEKA CZ s.r.o. was or is an authorized Baltic-region representative, with effective dates and exact territory.",
                "Inspect Özgenç's interactive dealer map and request confirmation for MB KAMITEKA and KAMITEKA CZ s.r.o. in Lithuania, Latvia, Estonia and Czechia.",
                "Ask TIGEMMA sales whether KAMITEKA is an authorized reseller, service partner, catalogue reseller or merely a customer, and request territory and validity."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm historical and current KIMLA appointment",
                "description": "A 2019 independent Lithuanian industry publication says MB KAMITEKA was an authorized Kimla representative in the Baltic States. Obtain manufacturer confirmation, dates, legal counterparty and territory.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Inspect Özgenç Makina interactive dealer map",
                "description": "Resolve whether MB KAMITEKA or KAMITEKA CZ s.r.o. appears as an appointed dealer in the Baltics or Czechia; retain screenshots/URL and manufacturer confirmation.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Confirm TIGEMMA commercial relationship",
                "description": "Ask TIGEMMA whether KAMITEKA is a reseller, service partner, customer or other commercial contact; record legal entity, territory, validity and role.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
