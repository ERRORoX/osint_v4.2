"""LeMans manufacturer-side regional contacts and refreshed KAMITEKA commercial footprint."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-lemans-manufacturer-contacts-commercial-footprint-20261230-v1"


def load_kamiteka_lemans_manufacturer_contacts_commercial_footprint():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    def item(name, entity_type, role, url, excerpt, confidence="high",
             verification="official_source", relationship="commercial_relationship"):
        return {
            "name": name, "entity_type": entity_type, "role": role,
            "confidence": confidence, "verification_status": verification,
            "relationship_type": relationship, "url": url, "excerpt": excerpt
        }

    sources = [
        {
            "name": "LeMans-branded manufacturer product brochure — regional sales contacts",
            "ok": True,
            "url": "https://sitemaps.lemans-cnc.cz/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf",
            "results": [
                item(
                    "LeMans — KAMITEKA listed as country sales contact across the Baltic states and Czechia",
                    "manufacturer_side_regional_sales_contact",
                    "A LeMans-branded product brochure hosted on the LeMans CNC domain lists KAMITEKA sales contacts for Lithuania, Latvia, Estonia and the Czech Republic, including KAMITEKA email addresses and telephone numbers. This is manufacturer-side published evidence that KAMITEKA is a designated regional sales contact/channel for LeMans products. The brochure does not specify exclusivity, legal distribution contract, commission structure, or validity dates. It also lists a UAE contact using the KAMITEKA domain; retain that as a regional contact listing, not proof of a separately incorporated UAE subsidiary.",
                    "https://sitemaps.lemans-cnc.cz/upload/file/%5B2024.07.19%5D%20LeMans%20Pipe%3ATube%20Fiber%20Solutions.pdf",
                    "LeMans Pipe/Tube Fiber Solutions brochure, version 2024-07-01: Lithuania sales@kamiteka.eu / +37060039776; Latvia sales@kamiteka.eu / +37167660646; Estonia sales@kamiteka.eu / +37267059777; Czech Republic info@kamiteka.cz / +420 774 176 616; United Arab Emirates info@kamiteka.com / +971 58 5875473."
                )
            ]
        },
        {
            "name": "KAMITEKA official website — current service footprint and delivery model",
            "ok": True,
            "url": "https://kamiteka.eu/",
            "results": [
                item(
                    "KAMITEKA — four-country service and installation footprint",
                    "company_operational_footprint",
                    "KAMITEKA's current homepage states that its engineers install, commission, train, maintain and repair machines in Lithuania, Latvia, Estonia and Czechia, and publishes service response/SLA statements. The projects page identifies Vilnius as head office/service centre, Latvia and Estonia as sales/service engineer coverage, and Czechia as business development/service. These are company-published operational claims and do not establish registered branches in each country.",
                    "https://kamiteka.eu/projects",
                    "The Projects page states: Lithuania — head office and service center in Vilnius; Latvia — sales and service engineers; Estonia — sales and service engineers; Czechia — business development and service. The homepage describes lifecycle services and a 48-hour service response SLA.",
                    "high", "company_published_operational_footprint", "regional_service_and_installation_coverage"
                ),
                item(
                    "KAMITEKA — 408 projects and service capabilities claimed on current homepage",
                    "company_operational_metric_claim",
                    "The current KAMITEKA homepage advertises '408 Projects' and lists machine installation, commissioning, operator training, preventive maintenance, repair, technical and remote support, spare parts and software updates. This is a current company-published metric/capability statement; project count has not been independently reconciled against customer references or completed-project records.",
                    "https://kamiteka.eu/",
                    "Homepage states '408 Projects' and lists installation, commissioning and start-up, operator training, preventive maintenance, machine repair, technical support, remote support, spare parts and consumables, machine relocation and software updates.",
                    "medium", "company_published_metric_not_independently_audited", "project_volume_and_service_capability_claim"
                )
            ]
        },
        {
            "name": "KAMITEKA Czech official showroom — VOLTER portfolio and address match",
            "ok": True,
            "url": "https://kamiteka.cz/show_room",
            "results": [
                item(
                    "KAMITEKA CZ — VOLTER Series L displayed in official showroom portfolio",
                    "documented_brand_showroom_presence",
                    "KAMITEKA CZ's official showroom page describes in-person machine demonstrations and lists VOLTER Series L among equipment available in its showroom/in-stock portfolio. VOLTER's official contact page lists its factory address at Zengrova 131, 280 02 Kolín IV, which is the same address KAMITEKA CZ gives for the showroom. This supports an actual commercial/display presence for VOLTER at the KAMITEKA showroom and a shared-address lead, but not a formal authorized-dealer contract, common ownership, or legal control.",
                    "https://kamiteka.cz/show_room",
                    "KAMITEKA showroom page: 'Our address: Zengrova 131, 280 02 Kolín IV' and lists 'VOLTER Series L' in the showroom product selection. VOLTER official contact page lists factory address Zengrova 131, 280 02 Kolín IV.",
                    "high", "two_official_websites_showroom_and_address_match", "brand_showroom_and_shared_address_candidate"
                )
            ]
        },
        {
            "name": "TIGEMMA and Özgenç — official manufacturer identity and KAMITEKA catalogue distinction",
            "ok": True,
            "url": "https://www.tigemma.cz/",
            "results": [
                item(
                    "TIGEMMA — manufacturer identity confirmed; KAMITEKA relationship remains catalogue-only",
                    "manufacturer_identity_and_unverified_channel_lead",
                    "TIGEMMA's own product documentation identifies TIGEMMA spol. s r.o. in Bělotín, Czech Republic, as the manufacturer of extraction and filtration equipment. KAMITEKA lists TIGEMMA-branded products in its catalogue, but the reviewed manufacturer-side sources do not name KAMITEKA as an authorized dealer or regional representative. Keep the product catalogue relationship separate from verified distribution status.",
                    "https://www.tigemma.cz/",
                    "TIGEMMA product documentation identifies TIGEMMA s.r.o., Bělotín 36, Czech Republic, and describes its filtration/extraction product range. KAMITEKA catalogue pages list TIGEMMA TFD/TFS/TIGTOWER products.",
                    "medium", "manufacturer_identity_verified_channel_not_verified", "catalogue_listing_only_pending_manufacturer_confirmation"
                ),
                item(
                    "Özgenç Makina — manufacturer identity and export reach; KAMITEKA authorization not found",
                    "manufacturer_identity_and_unverified_channel_lead",
                    "Özgenç's official website describes it as a Turkish manufacturer of PVC, aluminium and wooden window/door production machinery, with exports to 86 countries. KAMITEKA catalogue lists Özgenç machinery, but the reviewed official manufacturer source did not identify KAMITEKA as an authorized dealer. Treat the KAMITEKA relationship as catalogue presence only until the manufacturer confirms it.",
                    "https://ozgencmachine.com/",
                    "Özgenç official homepage identifies the company as a manufacturer and states exports to 86 countries; KAMITEKA lists Özgenç OMRM 125 in its catalogue.",
                    "medium", "manufacturer_identity_verified_channel_not_verified", "catalogue_listing_only_pending_manufacturer_confirmation"
                )
            ]
        },
        {
            "name": "KAMITEKA official contacts and service directory — country assignment",
            "ok": True,
            "url": "https://kamiteka.eu/contacts",
            "results": [
                item(
                    "KAMITEKA — named sales managers and service contacts by country",
                    "regional_sales_and_service_contact_directory",
                    "KAMITEKA's current contact page assigns sales managers to Latvia, Lithuania, Estonia and Czechia and publishes separate service/spare-parts channels for the Baltic states and Czechia. This supports an organized cross-border commercial and after-sales operating model; it does not by itself prove a legal branch or subsidiary in each country.",
                    "https://kamiteka.eu/contacts",
                    "The page lists sales managers by country (Latvia, Lithuania, Estonia, Czech Republic), service and repair contacts for Baltic states and Czechia, and a Czech office address at Havelcova 70, Kolín III.",
                    "high", "company_published_contact_directory", "regional_sales_and_after_sales_coverage"
                )
            ]
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "LeMans", "VOLTER", "TIGEMMA", "Özgenç Makina"],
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
        "selected_categories": ["partners", "products_brands", "projects", "digital_presence", "reputation"],
        "summary": {
            "research_scope": "manufacturer_side_lemans_regional_contacts_volter_showroom_tigemma_ozgenc_and_current_operational_footprint",
            "checked_at": "2026-12-30",
            "classification": "LeMans-branded manufacturer-domain brochure lists KAMITEKA sales contacts for Lithuania, Latvia, Estonia and Czechia, and a UAE contact using the KAMITEKA domain. This is the strongest newly found manufacturer-side regional channel evidence in this pass; it does not state exclusivity or contractual terms. VOLTER is listed in the KAMITEKA CZ showroom and shares the published Zengrova 131 address with VOLTER's factory. TIGEMMA and Özgenç are confirmed manufacturers with products in the KAMITEKA catalogue, but manufacturer authorization of KAMITEKA was not found.",
            "operational_caveats": "KAMITEKA's current website claims 408 projects and a four-country engineering/service footprint. These remain company-published claims, not independently audited totals. Country sales/service coverage does not automatically establish local subsidiaries or registered branches.",
            "verification_tasks": [
                "Request LeMans confirmation of the legal contracting entity, current status, territory and exclusivity, including whether the UAE contact represents an incorporated affiliate or only a sales contact.",
                "Request VOLTER confirmation of KAMITEKA CZ's dealer/reseller status and clarify the exact legal and operational arrangement at Zengrova 131.",
                "Ask TIGEMMA and Özgenç to confirm in writing whether KAMITEKA is an authorized reseller, and for which countries and product families.",
                "Reconcile the current 408-project claim against a dated project list and customer references."
            ]
        },
        "sources": sources
    }
    return save_research_report(report)
