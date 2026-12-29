"""Completion pass for the MB KAMITEKA partner-network dossier (2026-12-30)."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_partner_network_completion_20261230-v5"


def load_kamiteka_partner_network_completion():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    sources = [
        {
            "name": "KAMITEKA — current official contacts and country coverage",
            "ok": True,
            "url": "https://kamiteka.eu/contacts",
            "results": [
                {
                    "name": "KAMITEKA — regional sales, service and spare-parts operating model",
                    "entity_type": "company_published_regional_channel_structure",
                    "role": "KAMITEKA's current contacts page assigns sales managers to Lithuania, Latvia, Estonia and Czechia and separately publishes service and spare-parts contacts for the Baltic states and Czechia. This identifies KAMITEKA's own regional operating coverage, not external partner companies or registered branches in each country.",
                    "url": "https://kamiteka.eu/contacts",
                    "excerpt": "Contacts page lists sales managers by country (Latvia, Lithuania, Estonia, Czech Republic), service and spare-parts contacts for the Baltic states and Czechia, and the MB KAMITEKA Vilnius office at Savanorių pr. 151.",
                    "confidence": "high",
                    "verification_status": "current_company_published_regional_contact_directory",
                    "relationship_type": "company_owned_sales_service_coverage"
                }
            ]
        },
        {
            "name": "KAMITEKA — current public project register",
            "ok": True,
            "url": "https://kamiteka.eu/projects",
            "results": [
                {
                    "name": "KAMITEKA project portfolio — 408 projects across four countries",
                    "entity_type": "company_published_project_portfolio",
                    "role": "KAMITEKA's project register currently states 408 projects across Lithuania, Latvia, Estonia and Czechia. Individual published project cards include Özgenç Makina OMRM 113 in Latvia (October 2024), KIMLA BPF2131 in Lithuania (October 2024), KIMLA BPF1216 in Lithuania (September 2024), Eckert Sapphire Plasma in Lithuania (December 2023), VOLTER and Hwacheon installations, and ZMM Bulgaria C400TM in Lithuania (November 2024). These are company-published delivery/installation claims. The visible register does not disclose end-customer identities or contracts and does not establish manufacturer authorization.",
                    "url": "https://kamiteka.eu/projects",
                    "excerpt": "Projects page: 408 projects; countries LT, LV, EE, CZ. Example cards: Özgenç Makina OMRM 113 — Latvia, Oct 2024; KIMLA BPF2131 — Lithuania, Oct 2024; KIMLA BPF1216 — Lithuania, Sep 2024; Eckert Sapphire Plasma — Lithuania, Dec 2023; Hwacheon VESTA1000+ — Lithuania, Dec 2024; ZMM Bulgaria C400TM — Lithuania, Nov 2024.",
                    "confidence": "high",
                    "verification_status": "company_published_project_records_not_independent_customer_confirmation",
                    "relationship_type": "documented_company_claimed_equipment_deliveries"
                }
            ]
        },
        {
            "name": "KAMITEKA recruitment publication — LeMans own-brand manufacturing model",
            "ok": True,
            "url": "https://en.cvbankas.lt/serviso-inzinierius-e-serviso-technikas-e-cnc-iranga-vilniuje/1-14176646",
            "results": [
                {
                    "name": "LeMans — KAMITEKA own-brand and China contract-manufacturing statement",
                    "entity_type": "company_published_own_brand_oem_statement",
                    "role": "A KAMITEKA recruitment advertisement published on CVbankas describes LeMans as KAMITEKA's own brand and states that its machines are manufactured in China according to KAMITEKA's technical specifications. This independently accessible publication reproduces company recruitment copy, so it is evidence of KAMITEKA's own representation, not an independent audit of the factories. It corroborates the CEO's statement that KAMITEKA selects specialized Chinese manufacturers. The OEM factories and product-by-product legal manufacturers remain unidentified.",
                    "url": "https://en.cvbankas.lt/serviso-inzinierius-e-serviso-technikas-e-cnc-iranga-vilniuje/1-14176646",
                    "excerpt": "KAMITEKA Group recruitment text: 'Turime savo prekės ženklą LeMans, kurio staklės gaminamos Kinijoje pagal mūsų technines specifikacijas' — KAMITEKA says it has its own LeMans brand and its machines are manufactured in China to its technical specifications.",
                    "confidence": "high",
                    "verification_status": "company_published_own_brand_oem_model_oem_factory_identity_unresolved",
                    "relationship_type": "own_brand_and_china_oem_manufacturing"
                }
            ]
        },
        {
            "name": "TPS Technology — official manufacturer identity and KAMITEKA product page",
            "ok": True,
            "url": "https://www.tps-tech.com/",
            "results": [
                {
                    "name": "TPS Technology — manufacturer identity",
                    "entity_type": "manufacturer_identity",
                    "role": "The official TPS website identifies Hangzhou TPS Technology Co., Ltd. as a Chinese manufacturer of digital flatbed cutting systems and related sign/finishing machinery. The official site publishes info@tps-tech.com and a Zhejiang, China address. The reviewed public text does not name KAMITEKA as a dealer or partner.",
                    "url": "https://www.tps-tech.com/",
                    "excerpt": "TPS official website identifies Hangzhou TPS Technology Co., Ltd., describes digital cutting systems and publishes info@tps-tech.com and its Zhuji/Shaoxing, Zhejiang address.",
                    "confidence": "high",
                    "verification_status": "manufacturer_identity_verified_kamiteka_appointment_not_found_in_reviewed_text",
                    "relationship_type": "manufacturer_identity_partner_status_unverified"
                },
                {
                    "name": "TPS — KAMITEKA product-channel listing",
                    "entity_type": "company_published_product_brand_candidate",
                    "role": "KAMITEKA's own product page offers TPS cutters for non-metallic materials and describes the same digital-cutting product segment as TPS Technology's official site. This supports a commercial product-channel connection, but not a manufacturer-authorized dealership or exclusivity.",
                    "url": "https://kamiteka.eu/cnc-routers/tps-cutters",
                    "excerpt": "KAMITEKA product page titled 'TPS Cutters' describes TPS solutions for cutting non-metallic materials; TPS manufacturer site describes digital flatbed cutting systems for sign, packaging, textile and composite applications.",
                    "confidence": "high",
                    "verification_status": "commercial_product_channel_evidenced_manufacturer_authorization_unverified",
                    "relationship_type": "product_resale_or_supply"
                }
            ]
        },
        {
            "name": "CKLASER — official manufacturer identity and KAMITEKA brand listing",
            "ok": True,
            "url": "https://www.cklasermachine.com/",
            "results": [
                {
                    "name": "CKLASER / Guangzhou New CK Laser — manufacturer identity",
                    "entity_type": "manufacturer_identity",
                    "role": "CKLASER's official website identifies Guangzhou New CK Laser Co., Ltd. as a manufacturer of laser marking, engraving and cutting machinery, with R&D, production, sales and service activities. Its official contact page publishes a Guangzhou address and company email. The reviewed public pages do not name KAMITEKA as a dealer or authorized partner.",
                    "url": "https://www.cklasermachine.com/",
                    "excerpt": "CKLASER official website: brand active since 2006; manufacturer of laser marking/engraving/cutting machines. Official contact page identifies Guangzhou New CK Laser Co., Ltd. and publishes its Guangzhou address and email.",
                    "confidence": "high",
                    "verification_status": "manufacturer_identity_verified_kamiteka_appointment_not_found_in_reviewed_text",
                    "relationship_type": "manufacturer_identity_partner_status_unverified"
                },
                {
                    "name": "CKLASER — KAMITEKA CZ product-brand listing",
                    "entity_type": "company_published_product_brand_candidate",
                    "role": "KAMITEKA CZ's current 'Our brands' page identifies CKLASER as a laser marking/engraving brand and describes equipment for textile and metal applications. This is a company-published brand/product listing; the reviewed CKLASER official pages do not name KAMITEKA or establish an authorized distribution agreement.",
                    "url": "https://kamiteka.cz/all_brands",
                    "excerpt": "KAMITEKA CZ 'Our brands' page lists CKLASER and describes laser marking/engraving equipment; CKLASER official site identifies Guangzhou New CK Laser Co., Ltd. as the manufacturer.",
                    "confidence": "high",
                    "verification_status": "company_published_brand_portfolio_manufacturer_authorization_unverified",
                    "relationship_type": "company_claimed_product_brand_channel"
                }
            ]
        },
        {
            "name": "ECKERT — official distributor network and contact pages",
            "ok": True,
            "url": "https://eckert-cutting.com/about-us/distributors",
            "results": [
                {
                    "name": "ECKERT — international distributor network; KAMITEKA appointment unresolved",
                    "entity_type": "manufacturer_distributor_network_review",
                    "role": "ECKERT's official site confirms an international distributor network and presence in more than 20 European countries, but the reviewed public distributor page does not expose a text-searchable list naming KAMITEKA or a Baltic territory assignment. KAMITEKA's 2025 exhibitor profile lists Eckert as a trademark and its project register includes an Eckert Sapphire Plasma installation in Lithuania. This supports a commercial/project connection, not proof of an authorized KAMITEKA dealership.",
                    "url": "https://eckert-cutting.com/about-us/distributors",
                    "excerpt": "ECKERT official page describes distributors worldwide and operations in more than 20 European countries; the accessible page text does not name KAMITEKA. KAMITEKA's TECH INDUSTRY 2025 exhibitor profile lists Eckert among trademarks; KAMITEKA project register lists Eckert Sapphire Plasma in Lithuania, Dec 2023.",
                    "confidence": "medium",
                    "verification_status": "manufacturer_network_confirmed_specific_kamiteka_appointment_not_publicly_established",
                    "relationship_type": "commercial_project_connection_authorization_unverified"
                }
            ]
        },
        {
            "name": "TRANSFLUID — official European sales directory",
            "ok": True,
            "url": "https://www.transfluid.net/the-company/sales/sales-germany-and-europe",
            "results": [
                {
                    "name": "TRANSFLUID — European regional sales structure; KAMITEKA appointment not found",
                    "entity_type": "manufacturer_sales_network_review",
                    "role": "Transfluid's official sales directory identifies area sales managers for Eastern Europe and Northern Europe, but the reviewed public page does not name KAMITEKA as a dealer, distributor or local sales contact. KAMITEKA's TECH INDUSTRY 2025 exhibitor profile lists Transfluid among trademarks. The available evidence establishes a KAMITEKA-published brand association only; a formal sales or distribution relationship requires direct confirmation from Transfluid.",
                    "url": "https://www.transfluid.net/the-company/sales/sales-germany-and-europe",
                    "excerpt": "Transfluid official sales directory lists Sharif Osseiran-Bludau for Germany (East) & Eastern Europe and Felix Pritzel for Germany (North) & Northern Europe; KAMITEKA is not named in the reviewed page text. TECH INDUSTRY 2025 KAMITEKA profile lists Transfluid among trademarks.",
                    "confidence": "medium",
                    "verification_status": "manufacturer_sales_directory_reviewed_no_public_kamiteka_match_company_claim_exists",
                    "relationship_type": "company_claimed_brand_relationship_authorization_unverified"
                }
            ]
        },
        {
            "name": "VOLTER — official factory/contact and service pages",
            "ok": True,
            "url": "https://volter.com/contact",
            "results": [
                {
                    "name": "VOLTER — Czech factory and direct sales contact; KAMITEKA relationship requires clarification",
                    "entity_type": "manufacturer_contact_and_shared_address_lead",
                    "role": "VOLTER's official contact page lists its factory at Zengrova 131, 280 02 Kolín IV and publishes direct international sales and service contacts. KAMITEKA CZ's current contact page separately identifies Havelcova 70 as its contact address and Zengrova 131 as its showroom address. The shared showroom/factory address is an association lead only: it does not prove common ownership, agency, a current distribution agreement or exclusivity. KAMITEKA's historical channel description separately claimed official VOLTER distribution in the Baltic region; current manufacturer confirmation remains outstanding.",
                    "url": "https://volter.com/contact",
                    "excerpt": "VOLTER official contact page lists factory Zengrova 131, 280 02 Kolín IV. KAMITEKA CZ's current contact page lists Havelcova 70 as contact address and Zengrova 131 as showroom address. The shared showroom/factory address is a lead, not proof of corporate relationship.",
                    "confidence": "medium",
                    "verification_status": "shared_address_and_historical_company_distribution_claim_manufacturer_confirmation_pending",
                    "relationship_type": "possible_regional_sales_channel_shared_address_lead"
                }
            ]
        },
        {
            "name": "JUMSINFO — independent 2019 historical representative reference",
            "ok": True,
            "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
            "results": [
                {
                    "name": "KIMLA — historical authorized representative reference for MB KAMITEKA",
                    "entity_type": "independent_historical_partner_reference",
                    "role": "JUMSINFO's 2019 Lithuanian industry article describes MB KAMITEKA as an authorized representative of KIMLA (Poland) in the Baltic States. This is an independent historical reference, but it does not establish that the appointment remains active in 2026 or disclose a contract term or exclusivity.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 article identifies MB KAMITEKA as an authorized representative of KIMLA (Poland) in the Baltic States.",
                    "confidence": "high",
                    "verification_status": "independent_historical_authorized_representative_reference_current_status_unverified",
                    "relationship_type": "historical_authorized_representative"
                },
                {
                    "name": "BODOR — historical KAMITEKA product-channel reference (2019)",
                    "entity_type": "historical_company_published_product_brand",
                    "role": "The 2019 JUMSINFO profile of MB KAMITEKA lists Bodor among CNC milling and laser-cutting machine brands handled by the company. This is a historical third-party company profile describing KAMITEKA's commercial product range; it does not establish a current relationship or authorized dealership.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 company profile lists VOLTER, ThunderLaser and Bodor under CNC milling and laser-cutting machines.",
                    "confidence": "medium",
                    "verification_status": "historical_company_published_product_portfolio_current_status_unverified",
                    "relationship_type": "historical_product_channel_claim"
                },
                {
                    "name": "HANDTOP — historical KAMITEKA product-channel reference (2019)",
                    "entity_type": "historical_company_published_product_brand",
                    "role": "The 2019 JUMSINFO profile lists HandTOP among UV printer brands in KAMITEKA's commercial product range. This is a historical portfolio reference, not proof of a current supply or authorized distribution agreement.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 company profile lists HandTOP and Azon under UV printers.",
                    "confidence": "medium",
                    "verification_status": "historical_company_published_product_portfolio_current_status_unverified",
                    "relationship_type": "historical_product_channel_claim"
                },
                {
                    "name": "AZON — historical KAMITEKA product-channel reference (2019)",
                    "entity_type": "historical_company_published_product_brand",
                    "role": "The 2019 JUMSINFO profile lists Azon among UV printer brands in KAMITEKA's commercial product range. This is a historical portfolio reference, not proof of a current supply or authorized distribution agreement.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 company profile lists HandTOP and Azon under UV printers.",
                    "confidence": "medium",
                    "verification_status": "historical_company_published_product_portfolio_current_status_unverified",
                    "relationship_type": "historical_product_channel_claim"
                },
                {
                    "name": "RMA — historical KAMITEKA product-channel reference (2019)",
                    "entity_type": "historical_company_published_product_brand",
                    "role": "The 2019 JUMSINFO profile lists RMA in connection with laser-welding equipment for mass production. This is a historical portfolio reference, not proof of a current supply or authorized distribution agreement.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 company profile lists RMA in connection with laser-welding equipment for mass production.",
                    "confidence": "medium",
                    "verification_status": "historical_company_published_product_portfolio_current_status_unverified",
                    "relationship_type": "historical_product_channel_claim"
                },
                {
                    "name": "WARCOM — historical authorized representative reference for MB KAMITEKA",
                    "entity_type": "independent_historical_partner_reference",
                    "role": "The same 2019 JUMSINFO industry article describes MB KAMITEKA as an authorized representative of Warcom (Italy) in the Baltic States. This is an independent historical reference, but it does not establish that the appointment remains active in 2026 or disclose a contract term or exclusivity.",
                    "url": "https://jumsinfo.lt/lt/straipsniai/didziausios_2019_m_naujoves_metalo_apdirbimo_pramoneje",
                    "excerpt": "JUMSINFO 2019 article identifies MB KAMITEKA as an authorized representative of Warcom (Italy) in the Baltic States.",
                    "confidence": "high",
                    "verification_status": "independent_historical_authorized_representative_reference_current_status_unverified",
                    "relationship_type": "historical_authorized_representative"
                }
            ]
        },
        {
            "name": "KAMITEKA CZ — current brands and showroom information",
            "ok": True,
            "url": "https://kamiteka.cz/",
            "results": [
                {
                    "name": "KAMITEKA CZ — current self-published product-brand list",
                    "entity_type": "company_published_brand_portfolio",
                    "role": "KAMITEKA CZ's current website has an 'Our brands' section naming LeMans, VOLTER, TPS, CKLASER and Thunder Laser. This is a company-published brand/product portfolio statement and evidence of commercial representation on KAMITEKA CZ's site, not independent proof of an authorized distributor appointment for each brand.",
                    "url": "https://kamiteka.cz/",
                    "excerpt": "KAMITEKA CZ 'Our brands' section names LeMans, VOLTER, TPS, CKLASER and Thunder Laser and presents related product descriptions.",
                    "confidence": "high",
                    "verification_status": "company_published_brand_portfolio_authorization_not_independently_verified",
                    "relationship_type": "company_claimed_brand_product_channel"
                },
                {
                    "name": "TPS — KAMITEKA CZ product-brand listing",
                    "entity_type": "company_published_product_brand_candidate",
                    "role": "KAMITEKA CZ's current 'Our brands' section names TPS Digital Cutting Machine and describes digital cutting equipment for non-metallic materials. This is a company-published product-brand listing. The manufacturer identity, legal trademark owner and any current authorization or distribution agreement with KAMITEKA were not established in this pass.",
                    "url": "https://kamiteka.cz/",
                    "excerpt": "KAMITEKA CZ 'Our brands' section: 'TPS Digital Cutting Machine' and description of intelligent digital cutting equipment for non-metallic material.",
                    "confidence": "medium",
                    "verification_status": "company_published_brand_portfolio_manufacturer_and_authorization_unverified",
                    "relationship_type": "company_claimed_product_brand_channel"
                },
                {
                    "name": "CKLASER — KAMITEKA CZ product-brand listing",
                    "entity_type": "company_published_product_brand_candidate",
                    "role": "KAMITEKA CZ's current 'Our brands' section names CKLASER and describes laser marking/engraving equipment. This is a company-published product-brand listing. The manufacturer identity, legal trademark owner and any current authorization or distribution agreement with KAMITEKA were not established in this pass.",
                    "url": "https://kamiteka.cz/",
                    "excerpt": "KAMITEKA CZ 'Our brands' section identifies CKLASER as a laser marking/engraving brand.",
                    "confidence": "medium",
                    "verification_status": "company_published_brand_portfolio_manufacturer_and_authorization_unverified",
                    "relationship_type": "company_claimed_product_brand_channel"
                },
                {
                    "name": "KAMITEKA CZ — Czech showroom at Zengrova 131",
                    "entity_type": "company_published_showroom_location",
                    "role": "KAMITEKA CZ's contact page lists Havelcova 70 as its contact address and separately states that its showroom is at Zengrova 131, 280 02 Kolín IV. VOLTER's official contact page lists its factory at the same Zengrova 131 address. The co-location is a lead for clarifying the operating arrangement, not proof of common ownership or an agency relationship.",
                    "url": "https://kamiteka.cz/contact",
                    "excerpt": "KAMITEKA CZ contact page: Havelcova 70, 280 02 Kolín III as contact address; 'Our address: Zengrova 131, 280 02 Kolín IV' for the showroom.",
                    "confidence": "high",
                    "verification_status": "company_published_showroom_address_shared_with_volter_factory_requires_context",
                    "relationship_type": "shared_showroom_factory_address_lead"
                }
            ]
        },
        {
            "name": "WARCOM — official manufacturer profile and historical independent reference",
            "ok": True,
            "url": "https://warcom.it/about/?lang=en",
            "results": [
                {
                    "name": "WARCOM — historical KAMITEKA Baltic representation claim; current status unresolved",
                    "entity_type": "historical_partner_reference_and_manufacturer_identity",
                    "role": "WARCOM's current official profile confirms it is an Italian manufacturer with an international sales network. The reviewed official pages do not name KAMITEKA. The historical independent representation reference is recorded separately; current authorization, territory and validity period remain unverified.",
                    "url": "https://warcom.it/about/?lang=en",
                    "excerpt": "WARCOM official profile describes its Italian manufacturing history and worldwide sales network; the reviewed current contact/about pages do not name KAMITEKA.",
                    "confidence": "medium",
                    "verification_status": "independent_historical_reference_current_manufacturer_confirmation_pending",
                    "relationship_type": "historical_authorized_representative_claim"
                }
            ]
        },
        {
            "name": "LeMans — brand ownership and OEM sourcing distinction",
            "ok": True,
            "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
            "results": [
                {
                    "name": "LeMans — KAMITEKA own-brand/OEM model, not an ordinary independent partner",
                    "entity_type": "company_own_brand_oem_relationship",
                    "role": "KAMITEKA CEO Ivan Savickij publicly describes LeMans as KAMITEKA's own machinery brand and says the company selects products from specialized manufacturers, including manufacturers in China. LeMans's own website describes LeMans as a developer and manufacturer of equipment and tools. These statements can coexist as a brand/development and outsourced-production model, but the underlying OEM factories, legal owner of the LeMans trademark, product-by-product manufacturers and contractual structure are not disclosed in the reviewed sources. LeMans should therefore be classified as an own-brand/OEM relationship pending legal and manufacturing-chain verification, not simply counted as an external partner.",
                    "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
                    "excerpt": "KAMITEKA CEO calls LeMans 'our own machinery brand at Kamiteka' and describes selecting products from specialized manufacturers in China. LeMans website says it is a developer and manufacturer. Specific OEM factories and trademark ownership are not identified in these sources.",
                    "confidence": "high",
                    "verification_status": "company_owner_statement_own_brand_oem_chain_unresolved",
                    "relationship_type": "own_brand_and_oem_sourcing"
                }
            ]
        },
        {
            "name": "Özgenç Makina — official manufacturer profile and dealer locator",
            "ok": True,
            "url": "https://ozgencmachine.com/about",
            "results": [
                {
                    "name": "Özgenç Makina — manufacturer identity and dealer appointment not publicly confirmed",
                    "entity_type": "manufacturer_identity_and_dealer_locator_review",
                    "role": "Özgenç Makina's official profile describes the company as a Turkish manufacturer of PVC, aluminium and wooden window/door machinery, exporting to 86 countries. Its official contact page provides an 'Our Dealers' locator, but the accessible text does not expose a KAMITEKA listing. KAMITEKA's own project register records an Özgenç OMRM 113 installation in Latvia in October 2024. The installation supports a commercial delivery/project connection, not proof of current authorized dealership.",
                    "url": "https://ozgencmachine.com/about",
                    "excerpt": "Özgenç official profile: Turkish manufacturer, 40+ years, exports to 86 countries; official contact page includes 'Our Dealers' locator but accessible text does not name KAMITEKA. KAMITEKA project page records OMRM 113 in Latvia, October 2024.",
                    "confidence": "medium",
                    "verification_status": "manufacturer_identity_confirmed_dealer_locator_inconclusive_project_connection_documented",
                    "relationship_type": "commercial_project_connection_authorization_unverified"
                }
            ]
        },
        {
            "name": "KIMLA — official international sales contact review",
            "entity_type": "manufacturer_contact_directory_review",
            "role": "KIMLA's official contact page publishes international machine-sales, order-contract, logistics and technical-support contacts, but does not name KAMITEKA in the reviewed text. A 2019 JUMSINFO article independently described KAMITEKA as KIMLA's authorized representative in the Baltic States, while KAMITEKA's own historical channel description claimed official KIMLA distribution. The relationship is therefore historically corroborated but its current appointment and territory need confirmation from KIMLA.",
            "url": "https://kimla.pl/en/contact",
            "excerpt": "KIMLA official contact page lists international machine sales contact jjarzabek@kimla.pl and general sales kimla@kimla.pl; no KAMITEKA name appears in the reviewed page text. The 2019 independent JUMSINFO reference is recorded separately.",
            "confidence": "medium",
            "verification_status": "historical_independent_reference_current_manufacturer_confirmation_pending",
            "relationship_type": "historical_authorized_representative_claim"
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "MAZOJI BENDRIJA KAMITEKA", "KAMITEKA", "KAMITEKA CZ"],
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
        "selected_categories": ["partners", "products_brands", "projects", "manufacturer_relationships"],
        "summary": {
            "checked_at": "2026-12-30",
            "research_scope": "completion_and_current_crosscheck_of_partner_network",
            "key_findings": [
                "Thunder Laser has a direct manufacturer-domain Lithuania listing for MB KAMITEKA.",
                "LeMans publishes KAMITEKA contacts across several countries; KAMITEKA CEO describes LeMans as its own machinery brand using specialized OEM manufacturers. Treat it as an own-brand/OEM model, not a straightforward independent partner.",
                "KIMLA and Warcom have historical independent 2019 references describing KAMITEKA as an authorized Baltic representative; current appointment is not established by reviewed manufacturer pages.",
                "TIGEMMA, Özgenç Makina, Eckert and Transfluid have company-published product/brand/project connections, but current KAMITEKA authorization was not established in the reviewed manufacturer sources.",
                "VOLTER has a historical KAMITEKA distribution claim and a shared showroom/factory address at Zengrova 131 in Kolín; neither alone proves a current distributor agreement or corporate ownership. KAMITEKA CZ's current 'Our brands' section also lists TPS and CKLASER as product brands, without manufacturer authorization evidence in this pass.",
                "The current KAMITEKA contact page describes its own country sales/service coverage; it should not be confused with external partners.",
                "The project register documents machine installations, not manufacturer appointment or independent customer confirmation."
            ],
            "verification_tasks": [
                "Request written current status, legal counterparty, territory, product scope, start/end dates and exclusivity from KIMLA, Warcom, TIGEMMA, Özgenç Makina, Eckert, Transfluid, VOLTER, TPS Technology and Guangzhou New CK Laser.",
                "Ask Thunder Laser to clarify the precise legal role and validity of its Lithuania listing and whether any broader territory applies.",
                "Ask LeMans/KAMITEKA for LeMans trademark ownership, legal brand owner, named OEM factories, country of manufacture by product family and quality/warranty responsibility; the current company statements say production is sourced from specialized Chinese factories to KAMITEKA specifications but do not name them.",
                "Recheck legacy product-channel references from 2019 for Bodor, HandTOP, Azon and RMA and establish whether any relationship remains active.",
                "Inspect Özgenç and Eckert interactive dealer locators for Lithuania, Latvia, Estonia and Czechia; retain screenshots/dated evidence if KAMITEKA appears.",
                "Identify the end customers and project evidence only where publicly disclosed by the project owner or customer; do not infer identities from machine photos.",
                "Verify whether VOLTER and KAMITEKA CZ's historical shared Kolín address reflects a lease/showroom, group company, manufacturer-owned brand or another operational arrangement; do not infer ownership."
            ],
            "limitations": [
                "A manufacturer page that does not name KAMITEKA in accessible text does not prove that no private dealer agreement exists.",
                "Project and catalogue entries establish a published commercial/product connection, not authorization or exclusivity.",
                "Current partner status and contract dates require written confirmation where no current manufacturer listing is public."
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
