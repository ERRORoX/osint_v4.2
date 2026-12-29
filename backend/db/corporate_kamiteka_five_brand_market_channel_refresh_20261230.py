"""Current market-channel and catalogue refresh for KAMITEKA's five partner brands."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_five_brand_market_channel_refresh_20261230-v1"


def load_kamiteka_five_brand_market_channel_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA — current country sales, service and spare-parts footprint",
            "entity_type": "company_operational_footprint",
            "role": "KAMITEKA's current contacts page identifies country sales managers for Latvia, Lithuania, Estonia and the Czech Republic, and separately lists service/repair and spare-parts coverage for the Baltic States and Czechia. This is company-published evidence of its present commercial and after-sales footprint. It does not by itself prove manufacturer authorization for any particular brand or country.",
            "url": "https://kamiteka.eu/contacts",
            "excerpt": "Sales managers by country: Latvia, Lithuania, Estonia, Czech Republic. Service and repair: Baltic states / Czechia. Spare parts: Baltic states / Czechia.",
            "confidence": "high",
            "verification_status": "current_company_published_operational_footprint",
            "relationship_type": "company_operational_sales_service_coverage"
        },
        {
            "name": "KIMLA — independent 2023 event-organiser identification of KM CNC as Czech/Slovak distributor",
            "entity_type": "regional_distributor_scope_evidence",
            "role": "BVV, the organiser of the MSV industrial trade fair, published a 2023 article stating that KM CNC s.r.o. is the KIMLA distributor for the Czech and Slovak Republics and provides installation, warranty and post-warranty service and spare parts. KM CNC's own contact page repeats that designation. This is useful country-scope evidence: the Czech/Slovak channel is attributed to KM CNC, while the 2019 JUMSINFO article historically described MB KAMITEKA as KIMLA's authorized representative in the Baltic States. It does not establish whether the two appointments overlapped, changed over time or were non-exclusive.",
            "url": "https://www.bvv.cz/msv/aktuality/kimla-spickovy-vyrobce-cnc-stroju-a-rezacich-vlaknovych-laseru",
            "excerpt": "KM CNC s.r.o. je distributorem značky KIMLA pro Českou a Slovenskou republiku. [KM CNC s.r.o. is the distributor of KIMLA for the Czech and Slovak Republics.]",
            "confidence": "high",
            "verification_status": "independent_trade_fair_organiser_published_regional_distributor",
            "relationship_type": "kimla_czech_slovak_distributor_km_cnc"
        },
        {
            "name": "KIMLA — Venten Estonia commercial product and service channel",
            "entity_type": "regional_market_channel",
            "role": "Venten's current website presents a dedicated KIMLA product page with an Estonian sales engineer contact; Venten Machinery's site lists KIMLA among its machine brands and provides machinery service and maintenance information. This supports an active Estonian market-facing KIMLA sales channel. The reviewed Venten pages are Venten's own publications, not a KIMLA-hosted appointment statement, so classify as company-side channel evidence rather than manufacturer-confirmed authorization.",
            "url": "https://www.venten.ee/en/kimla",
            "excerpt": "Dedicated KIMLA product page; contact: Lauri Soosaar, Sales Engineer | Metalworking; +372 5837 8558. Venten Machinery also lists Kimla among its brands.",
            "confidence": "medium",
            "verification_status": "current_regional_reseller_self_presentation",
            "relationship_type": "kimla_estonia_sales_channel_company_claim"
        },
        {
            "name": "KAMITEKA — TECH INDUSTRY 2023 exhibitor catalogue lists KIMLA and Özgenç Makina trademarks",
            "entity_type": "third_party_trade_catalogue_brand_listing",
            "role": "The TECH INDUSTRY 2023 organiser's exhibitor catalogue lists KAMITEKA's trademarks as including KIMLA and Ozgenc Makina. This independently documents KAMITEKA's public representation of both brands in an industrial trade-fair exhibitor profile in 2023. It does not establish an appointment or authorization from either manufacturer and is historical rather than current.",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1557&subid=40089",
            "excerpt": "Trademarks: LeMans Fiber, LeMans Pressbrake, LeMans welding, HWACHEON, VOLTER, KIMLA, Ozgenc Makina, THUNDERLASER.",
            "confidence": "medium",
            "verification_status": "historical_third_party_exhibitor_catalogue_listing",
            "relationship_type": "historical_brand_representation_catalogue_listing"
        },
        {
            "name": "KAMITEKA — current TIGEMMA TFD/TFS/TIGTOWER product catalogue presence",
            "entity_type": "brand_product_catalogue_listing",
            "role": "KAMITEKA's current online catalogue contains dedicated product pages for TIGEMMA TFD and TFS filtration units and TIGTOWER filter towers. This is stronger evidence of an actual commercial product offering than a logo alone, but it remains a KAMITEKA-published catalogue and does not prove that TIGEMMA appointed KAMITEKA as an authorized distributor. TIGEMMA's own website identifies it as the manufacturer of industrial extraction and filtration systems; no KAMITEKA appointment was found in the reviewed TIGEMMA public contacts or homepage.",
            "url": "https://kamiteka.eu/filters/tigemma-tfd-filtration-units",
            "excerpt": "KAMITEKA catalogue has dedicated TIGEMMA TFD, TFS and TIGTOWER product pages with technical specifications. Manufacturer's official contact page lists TIGEMMA, spol. s.r.o., IČO 64088952 and sales contacts, but no KAMITEKA entry was found.",
            "confidence": "high",
            "verification_status": "company_catalogue_product_listing_manufacturer_appointment_unverified",
            "relationship_type": "tigemma_product_resale_or_catalogue_channel_unverified"
        },
        {
            "name": "KAMITEKA — Özgenç Makina RAPIDCUT 500 and SC 200 product listings",
            "entity_type": "brand_product_catalogue_listing",
            "role": "KAMITEKA's product catalogue contains dedicated Özgenç Makina RAPIDCUT 500 and SC 200 pages. The TECH INDUSTRY 2022 and 2023 exhibitor catalogues also list Ozgenc Makine among KAMITEKA's trademarks. Together these establish a sustained public product/brand offering from at least 2022 through the current catalogue snapshot, but do not establish manufacturer authorization. Özgenç's official dealer locator remains textually inconclusive and must be resolved by interactive map inspection or direct written confirmation.",
            "url": "https://kamiteka.eu/pvc-window-machines/ozgenc-makina-rapidcut-500",
            "excerpt": "KAMITEKA catalogue lists Özgenç Makina RAPIDCUT 500; a separate page lists SC 200. TECH INDUSTRY 2022/2023 exhibitor profiles also list Ozgenc Makine under KAMITEKA trademarks.",
            "confidence": "high",
            "verification_status": "company_catalogue_product_listing_manufacturer_appointment_unverified",
            "relationship_type": "ozgenc_product_resale_or_catalogue_channel_unverified"
        },
        {
            "name": "TIGEMMA — manufacturer describes itself as industrial extraction and filtration equipment producer",
            "entity_type": "manufacturer_business_profile",
            "role": "TIGEMMA's official website describes TIGEMMA spol. s r.o. as a Czech engineering manufacturer supplying industrial extraction and air-filtration systems and related equipment. It also lists customer references and services including installation and regular servicing. This clarifies the manufacturer's business and the relevant product market for KAMITEKA's TIGEMMA catalogue pages, but does not independently identify KAMITEKA as a dealer.",
            "url": "https://www.tigemma.cz/",
            "excerpt": "Tigemma, spol. s r.o. — Czech manufacturer of engineering equipment; supplies complete industrial extraction and air-filtration systems.",
            "confidence": "high",
            "verification_status": "manufacturer_official_business_profile",
            "relationship_type": "manufacturer_identity_and_product_scope"
        }
    ]

    sources = [{"name": item["name"], "ok": True, "url": item["url"], "results": [item]} for item in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KIMLA", "Özgenç Makina", "TIGEMMA", "KM CNC s.r.o.", "Venten OÜ"],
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
        "selected_categories": ["partners", "products_brands", "manufacturer_relationships", "commercial_footprint"],
        "summary": {
            "research_scope": "Refresh of current KAMITEKA operating footprint and historical/current market channels for KIMLA, Özgenç Makina and TIGEMMA",
            "checked_at": "2026-12-30",
            "classification": "KAMITEKA currently publishes country sales contacts for Latvia, Lithuania, Estonia and Czechia, with service/spare-parts coverage for the Baltics and Czechia. KIMLA: historical 2019 independent source describes KAMITEKA as authorized Baltic representative; current 2023 BVV event-organiser source names KM CNC as KIMLA distributor for Czechia/Slovakia, while Venten presents a current Estonia-facing KIMLA sales channel. No current manufacturer-hosted confirmation for KAMITEKA was found. Özgenç: KAMITEKA has dedicated product pages and historical trade-fair catalogue brand listings, but manufacturer dealer locator is inconclusive and appointment unverified. TIGEMMA: KAMITEKA has dedicated product pages; TIGEMMA official site confirms manufacturer identity/product scope but does not name KAMITEKA as appointed partner. Do not upgrade any of these three to current manufacturer-confirmed status without direct primary-source confirmation.",
            "verification_tasks": [
                "Ask KIMLA international sales to confirm whether MB KAMITEKA was/is appointed for Lithuania, Latvia and Estonia, and the effective dates; clarify whether KM CNC and Venten hold separate country appointments.",
                "Ask Özgenç Makina to confirm whether MB KAMITEKA or KAMITEKA CZ s.r.o. is an appointed dealer and for which countries; request a dealer locator entry or official written confirmation.",
                "Ask TIGEMMA to confirm whether KAMITEKA is an authorized reseller, service partner, customer or catalogue reseller, and the relevant territory and validity."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm current KIMLA Baltic appointment",
                "description": "Historical independent 2019 source calls MB KAMITEKA an authorized Baltic representative. Current market sources show KM CNC in CZ/SK and Venten's Estonia-facing KIMLA channel. Obtain direct manufacturer confirmation of KAMITEKA's present status, countries and validity.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Resolve Özgenç Makina dealer-map entry",
                "description": "Request written confirmation from Özgenç for MB KAMITEKA and KAMITEKA CZ s.r.o. in Lithuania, Latvia, Estonia and Czechia; ask for exact dealer-map country pins and appointment scope.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Confirm TIGEMMA reseller/service appointment",
                "description": "KAMITEKA's catalogue has dedicated TIGEMMA products. Ask TIGEMMA whether this reflects authorized resale, a customer relationship, third-party sourcing or another commercial arrangement.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
