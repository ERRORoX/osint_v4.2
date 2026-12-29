"""Independent-source expansion of MB KAMITEKA partner and manufacturer-channel research.
Records independent trade-directory corroboration and manufacturer/channel cross-checks.
A product listing or exhibitor trademark entry is not treated as proof of dealer authorization.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_independent_channel_expansion_20261230-v1"


def load_kamiteka_independent_channel_expansion():
    with get_db() as conn:
        if conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone():
            return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "KAMITEKA — independent trade-fair exhibitor and trademark record (2025)",
            "entity_type": "independent_trade_directory_partner_evidence",
            "role": "The independent event organiser's Tech Industry 2025 exhibitor catalogue publishes KAMITEKA's exhibitor profile and its submitted list of LeMans, Eckert, Transfluid, Kimla and Thunderlaser under 'Trademarks'. The page expressly states that catalogue information is supplied by participants and that the participant is liable for it. This is external publication of a company-submitted portfolio claim, not independent verification of the underlying relationships or manufacturer authorization.",
            "confidence": "high",
            "verification_status": "independent_trade_fair_catalogue_brand_association_not_authorization",
            "relationship_type": "independent_trade_fair_portfolio_corroboration",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
            "excerpt": "Tech Industry 2025 exhibitor entry for Kamiteka (Lithuania): Trademarks — LeMans, Eckert, Transfluid, Kimla, Thunderlaser."
        },
        {
            "name": "KAMITEKA — independent trade-fair exhibitor and trademark record (2023)",
            "entity_type": "independent_trade_directory_partner_evidence",
            "role": "The independent event organiser's Tech Industry 2023 exhibitor catalogue publishes KAMITEKA's submitted trademark list: LeMans Fiber, LeMans Pressbrake, LeMans welding, HWACHEON, VOLTER, KIMLA, Ozgenc Makina and THUNDERLASER. The page states that catalogue information is supplied by participants and the participant accepts liability. This is externally hosted company-submitted portfolio information, not independent verification of authorization by any manufacturer.",
            "confidence": "high",
            "verification_status": "independent_trade_fair_catalogue_brand_association_not_authorization",
            "relationship_type": "independent_trade_fair_portfolio_corroboration",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1557&subid=40089",
            "excerpt": "Tech Industry 2023 exhibitor entry lists trademarks: LeMans Fiber, LeMans Pressbrake, LeMans welding, HWACHEON, VOLTER, KIMLA, Ozgenc Makina, THUNDERLASER."
        },
        {
            "name": "Nanxing — manufacturer and European channel cross-check",
            "entity_type": "manufacturer_channel_allocation_crosscheck",
            "role": "Nanxing's official company page describes its international sales/service network and sales to more than 40 countries but does not publicly identify KAMITEKA in the reviewed page. A separate European machinery distributor RM SRL publicly describes itself as Nanxing official distributor and its Italian-language page specifies Greece, Serbia and Lithuania. This is a material regional-channel lead: it does not prove exclusivity or rule out a second reseller/subdealer arrangement with KAMITEKA. KAMITEKA's Nanxing-branded microsite independently confirms it markets Nanxing machinery and claims Baltic service.",
            "confidence": "high",
            "verification_status": "manufacturer_channel_competitor_or_overlap_lead_kamiteka_authorization_unverified",
            "relationship_type": "manufacturer_regional_channel_overlap_requires_confirmation",
            "url": "https://www.rmsrl.eu/pages/nanxing",
            "excerpt": "RM SRL's Nanxing page states 'Distributore ufficiale per Grecia / Serbia / Lituania' (official distributor for Greece / Serbia / Lithuania). Nanxing official about page describes its worldwide sales and service network; KAMITEKA is not named there."
        },
        {
            "name": "Hwacheon — independent trade-catalogue portfolio corroboration",
            "entity_type": "independent_trade_directory_brand_association",
            "role": "The 2023 Tech Industry exhibitor catalogue lists HWACHEON among KAMITEKA's trademarks. KAMITEKA's current catalogue also lists Hwacheon machining centres and lathes. This independently corroborates a historical commercial portfolio association, but no current manufacturer-side appointment of KAMITEKA was established in this review.",
            "confidence": "medium",
            "verification_status": "independent_historical_portfolio_association_current_authorization_unverified",
            "relationship_type": "historical_brand_portfolio_association",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1557&subid=40089",
            "excerpt": "Tech Industry 2023 catalogue lists HWACHEON in KAMITEKA's trademarks; KAMITEKA current product catalogue lists Hwacheon VESTA and CUTEX models."
        },
        {
            "name": "Eckert — independent trade-catalogue portfolio corroboration",
            "entity_type": "independent_trade_directory_brand_association",
            "role": "The 2025 Tech Industry exhibitor catalogue lists Eckert among KAMITEKA's trademarks. This independently corroborates commercial portfolio association in 2025. Eckert's own public distributor page describes a broad European network but does not expose a country list naming KAMITEKA in the reviewed material; appointment remains unverified.",
            "confidence": "high",
            "verification_status": "independent_trade_fair_portfolio_association_manufacturer_appointment_unresolved",
            "relationship_type": "trade_fair_portfolio_association",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
            "excerpt": "Tech Industry 2025 catalogue lists Eckert in KAMITEKA's trademarks; Eckert's public distributor page describes its European network without a publicly accessible KAMITEKA country entry."
        },
        {
            "name": "Transfluid — independent trade-catalogue and manufacturer-network cross-check",
            "entity_type": "independent_trade_directory_brand_association",
            "role": "The 2025 Tech Industry exhibitor catalogue lists Transfluid among KAMITEKA's trademarks. Transfluid's official sales network separately names Tapimer Oy for Estonia, Finland, Latvia and Lithuania and Tespo Engineering for the Czech Republic. KAMITEKA's inclusion in the trade catalogue supports portfolio association but does not establish authorized status; the published regional channel warrants clarification of any project, reseller or sub-distributor role.",
            "confidence": "high",
            "verification_status": "independent_portfolio_association_other_published_regional_channels_kamiteka_authorization_unverified",
            "relationship_type": "portfolio_association_with_regional_channel_crosscheck",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
            "excerpt": "Tech Industry 2025 lists Transfluid as a KAMITEKA trademark. Transfluid official sales network lists Tapimer Oy for EE/FI/LV/LT and Tespo Engineering s.r.o. for Czech Republic."
        },
        {
            "name": "KIMLA — independent trade-catalogue and historical representative evidence",
            "entity_type": "independent_authorized_representative_evidence",
            "role": "Two independent sources support different levels of relationship evidence: Tech Industry 2025 lists KIMLA as a KAMITEKA trademark; JUMSINFO's 2019 industry article explicitly described MB KAMITEKA as KIMLA's authorized representative in the Baltic States. The latter is historical independent authorization evidence; current appointment, exact legal entity and validity dates remain unconfirmed.",
            "confidence": "high",
            "verification_status": "historical_independent_authorized_representative_current_status_unverified",
            "relationship_type": "historical_authorized_baltic_representative",
            "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "excerpt": "JUMSINFO (2019) describes MB KAMITEKA as an authorized representative of KIMLA (Poland) in the Baltic States; Tech Industry 2025 independently lists KIMLA among KAMITEKA trademarks."
        },
        {
            "name": "Özgenç Makina — independent trade-catalogue portfolio corroboration",
            "entity_type": "independent_trade_directory_brand_association",
            "role": "The Tech Industry 2023 exhibitor catalogue lists Ozgenc Makina among KAMITEKA's trademarks. KAMITEKA also publishes an OMRM 113 project reference in Latvia. The trade catalogue independently corroborates portfolio association, while neither source establishes manufacturer authorization or dealer appointment; Özgenç's interactive dealer map remains unresolved from text-accessible content.",
            "confidence": "medium",
            "verification_status": "independent_historical_portfolio_association_dealer_appointment_unresolved",
            "relationship_type": "historical_trade_fair_portfolio_association",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1557&subid=40089",
            "excerpt": "Tech Industry 2023 catalogue lists Ozgenc Makina among KAMITEKA trademarks; KAMITEKA projects page contains an OMRM 113 Latvia project reference."
        },
        {
            "name": "Nanxing — KAMITEKA branded regional microsite",
            "entity_type": "company_brand_channel_evidence",
            "role": "A dedicated nanxing.kamiteka.eu microsite markets Nanxing woodworking machinery and states that KAMITEKA provides furniture CNC machine service throughout the Baltic States. This demonstrates a deliberate branded sales/service channel, but the microsite is controlled by or associated with KAMITEKA and is not independent manufacturer confirmation.",
            "confidence": "high",
            "verification_status": "company_controlled_brand_microsite_product_and_service_channel",
            "relationship_type": "regional_product_sales_and_service_channel_authorization_unverified",
            "url": "https://nanxing.kamiteka.eu/",
            "excerpt": "KAMITEKA's Nanxing-branded microsite describes Nanxing Machinery and says 'Furniture CNC machine service throughout the Baltic States'; contact details resolve to KAMITEKA."
        },
        {
            "name": "IECHO — product and service channel, appointment unverified",
            "entity_type": "company_catalogue_brand_channel",
            "role": "KAMITEKA markets IECHO BK4 and SK2 digital cutters and explicitly offers delivery, installation, operator training, service and spare parts. This supports an active commercial/service channel for IECHO equipment, but the reviewed public evidence does not establish that KAMITEKA is an authorized IECHO distributor.",
            "confidence": "medium",
            "verification_status": "company_product_and_service_channel_manufacturer_appointment_unverified",
            "relationship_type": "product_sales_installation_and_service_channel",
            "url": "https://kamiteka.eu/cnc-routers/iecho-cutters",
            "excerpt": "KAMITEKA IECHO page lists BK4 and SK2 models and states delivery, installation, operator training, service and spare parts by KAMITEKA engineers."
        },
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
                "verification_basis": "independent_trade_publication_or_manufacturer_channel_review",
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
        "selected_categories": ["partners", "manufacturer_relationships", "trade_fair_portfolio", "regional_channels"],
        "summary": {
            "research_scope": "Third-party hosted, participant-supplied trade-fair catalogue and manufacturer-channel expansion beyond the five homepage logos.",
            "checked_at": "2026-12-30",
            "methodology": "Trade-fair catalogues are third-party hosted but participant-supplied; they corroborate that KAMITEKA publicly submitted these brands as trademarks, not independent verification of the relationship or authorization. Manufacturer-side listings are treated as primary for appointment scope. Company-controlled product pages are labelled as company evidence. Missing public directory entries are recorded as unresolved, not as proof of no relationship.",
            "key_results": [
                "Tech Industry 2025 independently lists LeMans, Eckert, Transfluid, KIMLA and Thunderlaser as KAMITEKA trademarks.",
                "Tech Industry 2023 independently lists LeMans brands, Hwacheon, VOLTER, KIMLA, Özgenç Makina and Thunderlaser.",
                "JUMSINFO 2019 provides historical independent authorization evidence for KIMLA in the Baltic States.",
                "Nanxing's European channel page names RM SRL as official distributor for Lithuania, creating a regional channel-overlap lead; KAMITEKA's authorization remains unverified.",
                "IECHO is actively marketed with KAMITEKA installation and service, but manufacturer authorization remains unverified."
            ],
            "coverage_note": "The accessible independent public evidence has now been reviewed for the newly identified brands and regional channel leads. This is completion of the current open-source review pass, not proof that every brand is an authorized partner. Current authorization for several manufacturers remains unresolved without manufacturer confirmation or a published appointment record."
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
    }
    return save_research_report(report)
