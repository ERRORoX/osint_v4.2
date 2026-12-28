"""Supplemental source-backed partner and manufacturer network for MB KAMITEKA.

This is an idempotent evidence import. It distinguishes manufacturer identity,
company claims, commercial assortment, own brands and manufacturer-side
representation evidence. It does not infer a dealer contract from catalog presence.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-partner-network-supplement-20261228"

def load_kamiteka_partner_network_supplement():
    with get_db() as conn:
        already_loaded = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if already_loaded:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ", "KAMITEKA Middle East"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA",
                     "registration_number": "304256548", "tax_id": "LT100010424212",
                     "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "scope": "partners",
        "status": "completed",
        "summary": {
            "research_scope": "supplemental_partner_manufacturer_network",
            "checked_at": "2026-12-28",
            "key_correction": "Tigemma is independently identified by its own website as a Czech manufacturer; KAMITEKA markets Tigemma filtration products. This supports a commercial supplier/product relationship, not yet a manufacturer-verified authorized distributor mandate.",
            "confirmed_partner_count": 1,
            "confirmed_partner_note": "Thunder Laser Europe lists MAZOJI BENDRIJA KAMITEKA as its Lithuania contact. Other brands remain company-claimed, catalog-listed, project-delivery or own-brand relationships unless manufacturer-side authorization is found.",
            "own_brand_note": "KAMITEKA CEO publicly describes LeMans as KAMITEKA's own machinery brand and says it selects products from specialized manufacturers in China. Do not list LeMans as an independent external partner.",
            "volter_note": "KAMITEKA CZ and VOLTER publish the same Zengrova 131 Kolin IV address. This is a co-location/association lead only; ownership or corporate control is not established."
        },
        "sources": [
            {
                "name": "Thunder Laser Europe — official country contact directory",
                "ok": True, "url": "https://eu.thunderlaser.com/contact-us/",
                "results": [{
                    "name": "Thunder Laser Europe",
                    "entity_type": "manufacturer_verified_partner_contact",
                    "role": "Manufacturer-side Lithuania contact / regional sales partner listing for MB KAMITEKA.",
                    "confidence": "high", "verification_status": "manufacturer_verified",
                    "relationship_type": "regional_sales_contact",
                    "territory": "Lithuania", "validity": "Current page checked 2026-12-28",
                    "url": "https://eu.thunderlaser.com/contact-us/",
                    "excerpt": "Thunder Laser Europe's official Contact Us page lists Company: MAZOJI BENDRIJA KAMITEKA; Lithuania; contact Ivan Savickij; phone +370 633 33382; info@kamiteka.eu; VAT LT100010424212. This is direct manufacturer-side evidence of a regional contact/sales-partner relationship; it does not state exclusivity."
                }]
            },
            {
                "name": "Tigemma — official manufacturer identity and KAMITEKA product offer",
                "ok": True, "url": "https://www.tigemma.cz/",
                "results": [
                    {
                        "name": "TIGEMMA, spol. s r.o.",
                        "entity_type": "manufacturer_identity",
                        "role": "Czech industrial manufacturer of machinery, components and industrial extraction/filtration systems; belongs to Trojek group.",
                        "confidence": "high", "verification_status": "manufacturer_identity_verified",
                        "url": "https://www.tigemma.cz/",
                        "excerpt": "Tigemma's official website identifies TIGEMMA, spol. s r.o. as a Czech manufacturer of engineering equipment and components, supplying industrial extraction and air-filtration systems. It states the company belongs to the Trojek group."
                    },
                    {
                        "name": "Tigemma — KAMITEKA commercial product relationship",
                        "entity_type": "commercial_supplier_product_relationship",
                        "role": "KAMITEKA offers Tigemma-branded TFD/TFS filtration units and TIGTOWER products in its product catalogue. Commercial product relationship; authorized distributor mandate not independently confirmed.",
                        "confidence": "high", "verification_status": "commercial_relationship_evidenced",
                        "relationship_type": "product_resale_or_supply",
                        "url": "https://kamiteka.eu/filters/tigemma-tfd-filtration-units",
                        "excerpt": "KAMITEKA product page markets Tigemma TFD filtration units with model specifications and technical details. Tigemma's own website identifies the same product family and company as manufacturer. No manufacturer-side listing naming KAMITEKA as an authorized dealer was located in this search."
                    },
                    {
                        "name": "TIGEMMA legal identity",
                        "entity_type": "manufacturer_legal_identity",
                        "role": "Czech legal entity TIGEMMA, spol. s r.o.; IČO 64088952; Bělotín 36, 753 64, Czech Republic.",
                        "confidence": "high", "verification_status": "official_company_identity",
                        "url": "https://www.tigemma.cz/kontakty",
                        "excerpt": "Official Tigemma contact page gives TIGEMMA, spol. s.r.o., IČO 64088952, DIČ CZ64088952, Bělotín 36, 753 64, Czech Republic and tigemma@tigemma.cz."
                    }
                ]
            },
            {
                "name": "KAMITEKA CEO statement — LeMans own brand and sourcing model",
                "ok": True, "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
                "results": [{
                    "name": "LeMans",
                    "entity_type": "kamiteka_own_brand",
                    "role": "KAMITEKA's own machinery brand according to CEO Ivan Savickij; products are selected from specialized manufacturers, including manufacturers in China. Do not classify LeMans as an independent external partner.",
                    "confidence": "high", "verification_status": "company_owner_statement",
                    "relationship_type": "own_brand_and_oem_sourcing",
                    "url": "https://www.linkedin.com/posts/ivan-savickij-53b66084_automated-sheet-processing-with-lemans-fiber-activity-7499405915482378240-pMYD",
                    "excerpt": "Ivan Savickij describes LeMans as 'our own machinery brand at Kamiteka' and explains that KAMITEKA works with different specialized manufacturers in China, selecting products and bringing them together under the LeMans product family. The individual OEM factories are not named in this post."
                }]
            },
            {
                "name": "VOLTER and KAMITEKA CZ — official contact pages",
                "ok": True, "url": "https://sekisui.volter.com/service",
                "results": [{
                    "name": "VOLTER / KAMITEKA CZ co-location lead",
                    "entity_type": "corporate_association_lead",
                    "role": "VOLTER official service page gives Zengrova 131, 280 02 Kolín IV; KAMITEKA CZ lists Zengrova 131 as its showroom address. Shared address is a lead for corporate/operational association, not proof of ownership or a dealer contract.",
                    "confidence": "medium", "verification_status": "shared_address_requires_registry_review",
                    "relationship_type": "shared_address_or_operational_association",
                    "url": "https://sekisui.volter.com/service",
                    "excerpt": "VOLTER's official service page lists Zengrova 131, 280 02 Kolín IV, Czech Republic. KAMITEKA CZ's official contact page also identifies Zengrova 131 as its showroom address. Further Czech registry research is required before inferring common ownership or control."
                }]
            },
            {
                "name": "KAMITEKA official website — partner claims, products and current footprint",
                "ok": True, "url": "https://kamiteka.eu/",
                "results": [
                    {
                        "name": "KIMLA",
                        "entity_type": "company_claimed_partner_and_catalog_brand",
                        "role": "Named in KAMITEKA's partner presentation and listed in its product catalogue; project deliveries also appear in KAMITEKA portfolio. Manufacturer-side authorization not confirmed.",
                        "confidence": "high", "verification_status": "company_claim_and_commercial_relationship",
                        "url": "https://kamiteka.eu/products",
                        "excerpt": "KIMLA appears in KAMITEKA's own partner presentation and product catalogue; KAMITEKA's project portfolio includes KIMLA equipment. Catalog and project presence establish commercial activity, not current authorized distributor status."
                    },
                    {
                        "name": "Özgenç Makina",
                        "entity_type": "company_claimed_partner_and_catalog_brand",
                        "role": "Named in KAMITEKA partner presentation and listed in its catalogue; related PROFILE-CNC site markets Özgenç PVC/aluminium window machinery. Manufacturer-side authorization not confirmed.",
                        "confidence": "high", "verification_status": "company_claim_and_commercial_relationship",
                        "url": "https://profile-cnc.eu/",
                        "excerpt": "KAMITEKA's related PROFILE-CNC product site describes Özgenç Makina equipment for uPVC windows and doors; KAMITEKA's own catalogue lists Özgenç Makina. This evidences a commercial product channel, not manufacturer-confirmed authorization."
                    },
                    {
                        "name": "VOLTER",
                        "entity_type": "company_claimed_partner_and_catalog_brand",
                        "role": "Named in historical KAMITEKA distributor claims and current Czech product offering; current relationship and corporate structure require verification.",
                        "confidence": "high", "verification_status": "company_claim_and_commercial_relationship",
                        "url": "https://kamiteka.cz/",
                        "excerpt": "KAMITEKA CZ promotes VOLTER CNC routers and states they are made in the Czech Republic. A KAMITEKA YouTube company description historically called KAMITEKA an official distributor of VOLTER in the Baltic region. The current manufacturer-side authorization has not been independently established."
                    },
                    {
                        "name": "Eckert",
                        "entity_type": "catalog_and_project_brand",
                        "role": "Listed as a KAMITEKA trademark in the TECH INDUSTRY 2025 exhibitor catalogue and appears in KAMITEKA project records; authorization not independently confirmed.",
                        "confidence": "high", "verification_status": "catalog_and_project_evidence",
                        "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                        "excerpt": "TECH INDUSTRY 2025 exhibitor profile for KAMITEKA lists Eckert among its trademarks. KAMITEKA's project page lists an Eckert Sapphire Plasma installation in Lithuania. This is commercial/project evidence, not proof of current authorized dealership."
                    },
                    {
                        "name": "Hwacheon",
                        "entity_type": "catalog_and_project_brand",
                        "role": "Listed in KAMITEKA's 2022 trade-show catalogue and KAMITEKA project portfolio; authorization not independently confirmed.",
                        "confidence": "high", "verification_status": "catalog_and_project_evidence",
                        "url": "https://www.bt1.lv/ct/eng/part.php?id=1523&subid=36037",
                        "excerpt": "TECH INDUSTRY 2022 exhibitor profile lists Hwacheon among KAMITEKA trademarks; KAMITEKA project portfolio shows Hwacheon machines. This establishes historical commercial activity only."
                    },
                    {
                        "name": "Transfluid",
                        "entity_type": "catalog_and_company_claim",
                        "role": "Listed in KAMITEKA's 2022 and 2025 trade-show catalogues; no current manufacturer-side dealer listing located.",
                        "confidence": "high", "verification_status": "catalog_evidence_only",
                        "url": "https://www.bt1.lv/ct2/eng/part.php?id=1647&subid=46064",
                        "excerpt": "TECH INDUSTRY 2025 lists Transfluid among KAMITEKA trademarks; the 2022 catalogue also lists it. This supports a historical/currently advertised commercial brand relationship but not authorization."
                    },
                    {
                        "name": "Warcom",
                        "entity_type": "historical_catalog_brand",
                        "role": "Listed in KAMITEKA's 2022 trade-show catalogue; historical representation claims exist, but current authorization is not established.",
                        "confidence": "high", "verification_status": "historical_catalog_evidence",
                        "url": "https://www.bt1.lv/ct/eng/part.php?id=1523&subid=36037",
                        "excerpt": "The TECH INDUSTRY 2022 exhibitor catalogue lists Warcom among KAMITEKA trademarks. Warcom's official website identifies the Italian manufacturer but no KAMITEKA dealer relationship was found in the reviewed official pages."
                    }
                ]
            },
            {
                "name": "KAMITEKA company profile and regional structure",
                "ok": True, "url": "https://kamiteka.eu/lt/kontaktai",
                "results": [{
                    "name": "KAMITEKA regional sales coverage",
                    "entity_type": "company_operating_footprint",
                    "role": "KAMITEKA publishes country sales contacts for Latvia, Lithuania, Estonia and Czechia; these are company operating locations/coverage, not partner territories for every brand.",
                    "confidence": "high", "verification_status": "company_published_operating_footprint",
                    "url": "https://kamiteka.eu/lt/kontaktai",
                    "excerpt": "KAMITEKA's official contacts page lists sales managers for Latvia, Lithuania, Estonia and Czechia. The company separately describes service coverage in those countries. Brand-specific distribution territories must be verified individually."
                }]
            }
        ]
    }
    return save_research_report(report)
