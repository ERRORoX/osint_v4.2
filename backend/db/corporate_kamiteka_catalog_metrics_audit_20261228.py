"""Evidence-led catalogue, brand/IP and company-metric supplement for MB KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-catalog-metrics-audit-20261228-v1"


def load_kamiteka_catalog_metrics_audit():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    def item(name, entity_type, role, url, excerpt, confidence="high",
             verification="official_catalog_listing", relationship="catalogue_brand_listing"):
        return {
            "name": name, "entity_type": entity_type, "role": role,
            "confidence": confidence, "verification_status": verification,
            "relationship_type": relationship, "url": url, "excerpt": excerpt
        }

    sources = [
        {
            "name": "KAMITEKA official product catalogue — industrial brands",
            "ok": True, "url": "https://kamiteka.eu/",
            "results": [
                item("TIGEMMA", "manufacturer_brand_in_catalogue",
                     "KAMITEKA lists TIGEMMA industrial filtration equipment including TFS, TFD and TIGTOWER product lines. Catalogue presence is verified; independent authorized-dealer status and territory are not established by this page.",
                     "https://kamiteka.eu/filters/tigemma-tfs-filtration-units",
                     "KAMITEKA product page is titled 'Tigemma TFS filtration units' and describes the TIG TFS filtering device; companion official catalogue pages list TFD and TIGTOWER."),
                item("KIMLA", "manufacturer_brand_in_catalogue",
                     "KIMLA CNC milling machines and universal CNC cutters are listed in KAMITEKA's catalogue. This confirms product-range representation, not an exclusive or authorized distribution agreement.",
                     "https://kamiteka.eu/cnc-centers/kimla-cnc-milling-machines",
                     "The KAMITEKA page is titled 'KIMLA CNC milling machines' and describes the HSM Linear machining centre."),
                item("Özgenç Makina", "manufacturer_brand_in_catalogue",
                     "KAMITEKA lists Özgenç Makina PVC/aluminium profile processing equipment, including OMRM and WS models. Catalogue listing does not independently prove authorized dealer status.",
                     "https://kamiteka.eu/pvc-window-machines/ozgenc-makina-omrm-125",
                     "The KAMITEKA product page identifies 'Ozgenc Makina OMRM 125' as an automatic single-head PVC profile cutting machine designed for PVC and aluminium profiles."),
                item("Hwacheon", "manufacturer_brand_in_catalogue",
                     "Hwacheon CUTEX CNC lathes are listed in KAMITEKA's product catalogue. This supports a commercial product-range link, not a confirmed authorization.",
                     "https://kamiteka.eu/cnc-centers/hwacheon-cutex-160",
                     "The KAMITEKA page is titled 'Hwacheon CUTEX-160' and describes a horizontal CNC lathe."),
                item("Transfluid", "manufacturer_brand_in_catalogue",
                     "Transfluid pipe-processing equipment, including T Cut and T Bend, is listed in KAMITEKA's catalogue. No independent manufacturer dealer-locator evidence is established here.",
                     "https://kamiteka.eu/pipe-processing-machines/transfluid-t-cut",
                     "The KAMITEKA page is titled 'Transfluid T Cut' and describes chipless orbital tube-cutting machines."),
                item("Kayakocvib", "manufacturer_brand_in_catalogue",
                     "Kayakocvib surface-finishing equipment is listed in KAMITEKA's catalogue, including KSM, KVM and FPM series. Listing does not itself prove a formal partnership.",
                     "https://kamiteka.eu/circular/kayakocvib-series-ksm",
                     "The KAMITEKA page is titled 'Kayakocvib Series KSM' and describes centrifugal disc finishing machines."),
                item("Robomat", "manufacturer_brand_in_catalogue",
                     "A Robomat 2212 automatic stirrup/wire-bending machine is listed in KAMITEKA's catalogue. This confirms product offering, not the contractual role of KAMITEKA.",
                     "https://kamiteka.eu/wire-bending/robomat-2212-automatic-stirrup-bending-machine",
                     "The KAMITEKA page identifies model ROBOMAT-2212 and provides machine specifications."),
                item("ABB Robotics", "manufacturer_brand_in_catalogue",
                     "ABB paint robots and SCARA robots appear as dedicated product pages in KAMITEKA's catalogue. This confirms product-range promotion, not authorized reseller status.",
                     "https://kamiteka.eu/robots/abb-paint-robot",
                     "The KAMITEKA product page is titled 'ABB Paint robot' and describes ABB Robotics solutions."),
                item("IECHO", "manufacturer_brand_in_catalogue",
                     "IECHO digital cutters are listed with KAMITEKA delivery, installation, operator training, Baltic service and spare-parts support claims. This is stronger evidence of a sales/service offering, but not proof of manufacturer authorization.",
                     "https://kamiteka.eu/cnc-routers/iecho-cutters",
                     "The page states delivery, installation and operator training by KAMITEKA engineers, plus service and spare parts from its Baltic team."),
                item("TPS", "manufacturer_brand_in_catalogue",
                     "TPS non-metal digital cutters are listed in KAMITEKA's catalogue. The page supports product representation only; authorization and legal relationship remain unverified.",
                     "https://kamiteka.eu/cnc-routers/tps-cutters",
                     "The KAMITEKA page is titled 'TPS Cutters' and describes complete cutting solutions for non-metallic materials."),
                item("Nanxing", "manufacturer_brand_in_catalogue",
                     "Nanxing woodworking machinery is promoted through the dedicated nanxing.kamiteka.eu subdomain, which uses KAMITEKA's Vilnius contact details. This supports a KAMITEKA-operated or affiliated sales channel, not an independently proven authorized dealership.",
                     "https://nanxing.kamiteka.eu/",
                     "The subdomain displays +370 633 33382, Vilnius Savanorių pr. 151 and info@kamiteka.eu and presents Nanxing woodworking machinery."),
                item("VOLTER / VOLTER TECH", "manufacturer_brand_in_catalogue",
                     "VOLTER CNC routers are listed in KAMITEKA's catalogue; KAMITEKA CZ separately describes VOLTER TECH as made in the Czech Republic. Product presence is supported, while manufacturer ownership and dealer contract should be independently checked.",
                     "https://kamiteka.eu/cnc-routers/volter-series-l",
                     "The KAMITEKA page is titled 'Volter Series L' and describes VOLTER L-series CNC routers."),
                item("LeMans", "company_owned_or_controlled_trademark_brand",
                     "LeMans is both a KAMITEKA-promoted machinery brand and a trademark registered to MB KAMITEKA. The Czech KAMITEKA site describes LeMans as a developer and manufacturer of sheet-metal processing equipment. The trademark record is stronger evidence of brand ownership than a catalogue listing.",
                     "https://www.topimones.lt/registras/mb-kamiteka/zenklai",
                     "VPB/data.gov.lt-derived trademark page lists one active MB KAMITEKA trademark, LeMans, registration no. 84194, registered 2021-06-14; KAMITEKA CZ describes LeMans as a developer and manufacturer.",
                     "high", "official_ip_registry_aggregated_record", "registered_trademark_owned_by_company"),
                item("Thunder Laser", "manufacturer_brand_in_catalogue",
                     "Thunder Laser machines are presented on KAMITEKA CZ's official website. The evidence supports commercial offering in the Czech channel, but does not independently establish a formal authorized-distributor agreement.",
                     "https://kamiteka.cz/about",
                     "KAMITEKA CZ's About page includes Thunder Laser among its displayed brands and product range."),
            ]
        },
        {
            "name": "KAMITEKA official Czech site — showroom and own-brand positioning",
            "ok": True, "url": "https://kamiteka.cz/about",
            "results": [
                item("KAMITEKA CZ Kolín showroom — Zengrova 131", "showroom_location",
                     "KAMITEKA CZ's About page identifies a showroom at Zengrova 131, 280 02 Kolín IV. This differs from the Havelcova 70, Kolín III address in the site's footer/contact details; preserve both as a location discrepancy until confirmed.",
                     "https://kamiteka.cz/about",
                     "The About page says 'Our address: Zengrova 131, 280 02 Kolín IV' while the page footer shows Havelcova 70, 280 02 Kolín III.",
                     "high", "official_company_site_address_conflict", "showroom_and_workshop_location"),
                item("LeMans — KAMITEKA-developed/manufactured brand claim", "company_brand_positioning",
                     "KAMITEKA CZ describes LeMans as a developer and manufacturer of sheet-metal processing equipment. This is a company-published brand positioning statement; independent manufacturing-site evidence is not yet established.",
                     "https://kamiteka.cz/about",
                     "The page states: 'LeMans is a developer and manufacturer of equipment and tools for sheet metal processing.'",
                     "high", "company_published_brand_claim", "own_brand_manufacturer_claim"),
                item("VOLTER TECH — Czech-made CNC router claim", "manufacturer_origin_claim",
                     "KAMITEKA CZ states VOLTER TECH CNC routers are made in the Czech Republic. This is a company-published origin claim and should be checked against the manufacturer's legal identity and production site.",
                     "https://kamiteka.cz/about",
                     "The page states: 'VOLTER TECH CNC routers made in CZ.'",
                     "medium", "company_published_origin_claim", "brand_origin_claim")
            ]
        },
        {
            "name": "KAMITEKA official company profile — spare parts and insurance statements",
            "ok": True, "url": "https://kamiteka.eu/about-us",
            "results": [
                item("KAMITEKA spare-parts inventory — €120,000 company-stated value", "company_operational_asset_claim",
                     "KAMITEKA states that its warehouse stocks €120,000 worth of spare parts. This is a company-published operational claim, not an audited inventory valuation.",
                     "https://kamiteka.eu/about-us",
                     "The official About page says the company stocks €120,000 worth of spare parts in its warehouse.",
                     "medium", "company_statement_not_independently_audited", "spare_parts_inventory_claim"),
                item("KAMITEKA annual sales growth — over 30% company-stated", "company_performance_claim",
                     "KAMITEKA's About page states over 30% sustained growth in annual sales. The statement is not tied on that page to a defined period or audited calculation; external financial series show a 2025 revenue decline versus 2024.",
                     "https://kamiteka.eu/about-us",
                     "The official About page states 'Over 30% sustained growth in annual sales'; the page does not specify the measurement period.",
                     "medium", "company_statement_period_unspecified", "company_performance_claim")
            ]
        },
        {
            "name": "Lithuanian business-data providers — MB KAMITEKA 2025 metrics",
            "ok": True, "url": "https://okredo.com/lt-lt/imone/mb-kamiteka-304256548",
            "results": [
                item("MB KAMITEKA — 2025 revenue €3,129,638 and net loss €104,347", "company_financial_metric",
                     "Okredo's company profile reports 2025 revenue of €3,129,638 and net loss of €104,347. Rekvizitai independently displays the same 2025 revenue and net-loss figures. These data contradict any unqualified characterization of 2025 as profitable or sustained growth.",
                     "https://rekvizitai.vz.lt/imone/kamiteka/apyvarta/",
                     "2025 sales revenue €3,129,638; net profit/loss -€104,347. 2024 revenue was €3,341,371, so 2025 revenue declined year-on-year.",
                     "high", "two_business_data_provider_records", "financial_performance"),
                item("MB KAMITEKA — employee count discrepancy, 13–16 reported", "company_headcount_metric",
                     "Business-data providers report differing employee counts: Okredo reports 16 based on SODRA data dated 2026-12-04; Scoris reports 13. The count is time- and methodology-sensitive and should be shown as a range/source discrepancy, not a single definitive headcount.",
                     "https://scoris.lt/en/imone/304256548",
                     "Okredo reports 16 employees based on SODRA data dated 2026-12-04; Scoris reports 13 employees on its company overview. These are secondary aggregations with potentially different snapshots.",
                     "medium", "secondary_sources_disagree", "headcount_metric_discrepancy")
            ]
        },
        {
            "name": "LeMans trademark — WIPO/VPB-derived record",
            "ok": True, "url": "https://www.topimones.lt/registras/mb-kamiteka/zenklai",
            "results": [
                item("LeMans trademark no. 84194 — registered to MB KAMITEKA", "registered_trademark",
                     "Lithuanian VPB data via data.gov.lt, as displayed by TopĮmonės, lists one active trademark for MB KAMITEKA: LeMans, registration no. 84194, registered 2021-06-14. WIPO-derived trademark information also identifies MB KAMITEKA as applicant/owner. This supports trademark ownership, not necessarily factory ownership or manufacturing of every product marketed under the brand.",
                     "https://www.topimones.lt/registras/mb-kamiteka/zenklai",
                     "The page states one active registered trademark, LeMans, no. 84194, registration date 2021-06-14; source attribution is VPB via data.gov.lt.",
                     "high", "national_trademark_register_data_via_open_data", "trademark_ownership")
            ]
        },
        {
            "name": "KAMITEKA procurement metrics — discrepancy note",
            "ok": True, "url": "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
            "results": [
                item("MB KAMITEKA — user-supplied 54 procurement figure not independently confirmed", "procurement_metric_discrepancy",
                     "The supplied report's 54 public-procurement figure is not independently substantiated by the reviewed sources. A previously reviewed VPT/data.gov.lt-derived aggregator reports 75 published contract records and 46 contracting authorities for 2019-06-10 to 2026-08-17. These are records, not necessarily 75 tender wins; counts from different sources and coverage periods must not be mixed.",
                     "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
                     "The aggregator reports 75 contract records and 46 contracting authorities; the source caveat says the dataset can omit records where supplier codes are absent.",
                     "medium", "official_open_data_aggregator_count_discrepancy", "procurement_data_quality_note")
            ]
        },
        {
            "name": "KAMITEKA specialist subdomain — EXCITECH claim not verified in reviewed pages",
            "ok": False, "url": "https://excitech.kamiteka.eu/",
            "error": "The subdomain and brand association were supplied in the draft report, but a usable page-level primary source was not retrieved in this pass. Retain as an unverified research lead; do not promote to a confirmed catalogue relationship."
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "LeMans"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "research",
        "selected_categories": ["partners", "products_brands", "digital_presence", "projects", "reputation"],
        "summary": {
            "research_scope": "catalogue_brand_relationships_trademark_financial_and_operational_metrics",
            "checked_at": "2026-12-28",
            "classification": "The saved catalogue brands are classified as products/brands promoted in KAMITEKA-controlled web properties. They are not automatically represented as authorized distributors, exclusive partners or legal affiliates. Only trademark ownership for LeMans is supported by a register-derived record.",
            "metrics_caveats": "2025 revenue €3,129,638 and net loss €104,347; 2025 revenue is lower than 2024. Headcount differs between providers (13 Scoris vs 16 Okredo/SODRA snapshot). The €120,000 spare-parts stock and >30% annual growth are company-published statements, not audited metrics. The 54 procurement count is not verified; prior VPT-derived aggregate reported 75 records/46 buyers.",
            "not_confirmed": ["208 completed projects", "54 public procurement procedures as a lifetime total", "EXCITECH subdomain content/brand relationship", "formal authorized-dealer status for every catalogue brand", "Eckert product range in this pass", "exclusive or territorial distribution rights"]
        },
        "sources": sources
    }
    return save_research_report(report)
