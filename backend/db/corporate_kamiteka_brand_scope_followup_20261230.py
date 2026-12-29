"""Brand-scope follow-up: BOCHU Baltic channel, TIGEMMA evidence, and project-page review."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_brand_scope_followup_20261230-v1"


def load_kamiteka_brand_scope_followup():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "EUROWELD GROUP UAB — detailed official BOCHU partnership claim for Lithuania, Latvia and Estonia (20 October 2026)",
            "entity_type": "third_party_company_published_partner_claim",
            "role": "EUROWELD GROUP's own website publication dated 20 October 2026 explicitly states that UAB EUROWELD GROUP entered an official partnership with Shanghai BOCHU Electronic Technology Co., Ltd. It specifies the territory as Lithuania, Latvia and Estonia and describes scope including BOCHU BLT laser heads, spare parts, diagnostics, repair, CypNest/TubeST software, FSCUT controls, installation, configuration, training and technical support. It also says service engineers completed specialized training at BOCHU headquarters in China. This is a detailed first-party statement by EUROWELD GROUP, not a BOCHU-hosted appointment record or contract. The 2026 TECH INDUSTRY organizer catalogue separately repeats the official BOCHU partner claim and lists BOCHU in the company's trademarks; that is an event-organizer publication of the exhibitor's supplied profile, not manufacturer confirmation. KAMITEKA's own BOCHU claims specify Czech/Slovak wear-parts sales authorization for KAMITEKA CZ and a general authorized-representative claim. The public descriptions therefore show a potentially complementary or overlapping channel: EUROWELD Baltic-wide multi-product support vs KAMITEKA CZ wear-parts in CZ/SK and broader unspecified representative scope. No conflict or exclusivity can be inferred without BOCHU's written scope confirmation.",
            "url": "https://en.euroweldgroup.lt/post/bochu-partner-in-baltics",
            "excerpt": "EUROWELD GROUP publication dated 20 October 2026: entered into official partnership with Shanghai BOCHU; offers BLT heads, parts, repairs, CypNest/TubeST, FSCUT controls and service across Lithuania, Latvia and Estonia; engineers trained at BOCHU headquarters in China. TECH INDUSTRY 2026 catalogue also describes EUROWELD as official BOCHU partner in the Baltics.",
            "confidence": "high",
            "verification_status": "detailed_partner_claim_published_by_euroweld_and_event_organizer_manufacturer_confirmation_contract_and_exclusivity_pending",
            "relationship_type": "bochu_baltic_partner_claim_euroweld_group"
        },
        {
            "name": "TECH INDUSTRY 2026 exhibitor catalogue — EUROWELD GROUP BOCHU product and territory claim",
            "entity_type": "trade_fair_organizer_exhibitor_profile",
            "role": "The TECH INDUSTRY 2026 organizer's exhibitor catalogue lists EUROWELD GROUP UAB in Lithuania and reproduces its statement that it is an official BOCHU partner in the Baltic States, offering software, control systems, laser heads, repairs, spare parts and training. BOCHU is included in the exhibitor's trademark list. This is a separate publication channel from EUROWELD's own website, but the exhibitor profile is likely supplied by the exhibitor and is not equivalent to confirmation hosted by BOCHU.",
            "url": "https://www.bt1.lv/ct2/eng/part.php?id=1686&subid=48709",
            "excerpt": "TECH INDUSTRY 2026 catalogue: EUROWELD GROUP, Lithuania; 'As an official BOCHU partner in the Baltics'; BOCHU appears in trademark list; described product/service scope includes software, controls, laser heads, repairs, spare parts and training.",
            "confidence": "medium",
            "verification_status": "trade_fair_organizer_profile_repeats_exhibitor_claim_not_manufacturer_confirmation",
            "relationship_type": "bochu_baltic_partner_claim_trade_fair_profile"
        },
        {
            "name": "TIGEMMA official website — manufacturer identity, customer-reference logos and public contact route",
            "entity_type": "manufacturer_primary_source_and_reference_page_review",
            "role": "TIGEMMA's official website identifies TIGEMMA, spol. s r.o. as a Czech engineering and industrial air-filtration manufacturer and member of Trojek Group. Its homepage includes a 'Significant customers' logo panel and references/projects, including Dlouhé stráně pumped-storage hydroelectric plant and Belleli Energy, Mantova. The official contact page identifies the company by IČO 64088952 and DIČ CZ64088952 and publishes sales, project-management, service and purchasing contacts. The reviewed public homepage and contacts page do not name KAMITEKA. This is a bounded negative check of those pages only, not evidence that no reseller relationship exists. KAMITEKA's own catalogue contains dedicated TIGEMMA TFD/TFS/TIGTOWER product pages, which establishes active product marketing by KAMITEKA but not a manufacturer appointment or a specific delivered installation.",
            "url": "https://www.tigemma.cz/",
            "excerpt": "TIGEMMA official site: Czech engineering/industrial air-filtration manufacturer, member of Trojek Group; customer reference logos and project references; official contacts page lists IČO 64088952 and sales/service contacts. No KAMITEKA name found on reviewed homepage/contact page. KAMITEKA has TIGEMMA TFD/TFS/TIGTOWER catalogue pages.",
            "confidence": "medium",
            "verification_status": "manufacturer_primary_source_identity_and_contacts_verified_partner_relationship_not_confirmed_or_disproved",
            "relationship_type": "tigemma_manufacturer_identity_and_kamiteka_catalogue_channel"
        },
        {
            "name": "KAMITEKA project register — 408 projects, 4 countries, published 2024 installation records for Özgenç and KIMLA",
            "entity_type": "company_published_project_register_review",
            "role": "KAMITEKA's current projects page states 408 projects across Lithuania, Latvia, Estonia and Czechia and allows project-level inspection. The individual Özgenç OMRM 113 page describes a Latvia installation in October 2024, identifies the machine type, 5.5 kW motor, 6–8 bar air pressure, 1,185 kg weight and a three-image gallery (machine, pneumatic controls, electrical cabinet). The individual KIMLA BPF2131 page describes a Lithuania installation in October 2024 with a three-image gallery (router, side view, machining head). Neither page names the end customer, provides a serial number, acceptance certificate, invoice or independent customer confirmation. The evidence supports specific KAMITEKA-published installation claims, not manufacturer authorization or verified customer identity.",
            "url": "https://kamiteka.eu/projects",
            "excerpt": "Projects page states 408 projects and four countries (LT, LV, EE, CZ). Individual records: Özgenç OMRM 113, Latvia, October 2024, 5.5 kW, 6–8 bar, 1,185 kg; KIMLA BPF2131, Lithuania, October 2024; each with a three-image installation gallery. Customer identities and independent acceptance evidence are not disclosed.",
            "confidence": "medium",
            "verification_status": "detailed_company_published_installation_records_customer_identity_and_independent_acceptance_pending",
            "relationship_type": "kimla_and_ozgenc_project_installation_claims"
        },
        {
            "name": "Özgenç Makina official dealer locator — interactive map remains unresolved",
            "entity_type": "manufacturer_primary_source_dealer_locator_review",
            "role": "Özgenç Makina's official contact page identifies M.S.K. Motor Kompressor Makina San.Tic.Ltd.Şti. in Bursa and contains an 'Our Dealers' section whose instructions say to hover or tap a pin to see represented countries. The accessible page text does not expose a country-by-country dealer list or identify KAMITEKA. The locator therefore remains unresolved because its interactive map data is not present in the extracted text. This must not be interpreted as a negative confirmation or proof of no appointment. The manufacturer's About page says it exports to 86 countries, which makes the dealer map a relevant but still incomplete route for identifying Baltic representation.",
            "url": "https://ozgencmachine.com/contact",
            "excerpt": "Official Özgenç contact page: 'Our Dealers'; hover/tap a pin to see represented country; accessible text lists manufacturer in Bursa but no KAMITEKA. About page states 86 export countries. Interactive map not resolved by text extraction.",
            "confidence": "medium",
            "verification_status": "official_manufacturer_interactive_dealer_locator_not_resolved_in_text_extraction",
            "relationship_type": "ozgenc_dealer_locator_review_inconclusive"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "TIGEMMA, spol. s r.o.", "Özgenç Makina", "Ozgenc Makina", "KIMLA", "Shanghai BOCHU Electronic Technology Co., Ltd.", "UAB EUROWELD GROUP"],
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
        "selected_categories": ["partners", "manufacturer_verification", "customer_projects", "market_channels"],
        "summary": {
            "research_scope": "Manufacturer-side page review for TIGEMMA and Özgenç, individual KAMITEKA project-page review, and BOCHU Baltic partner-claim scope comparison",
            "checked_at": "2026-12-30",
            "classification": "The strongest new development is a detailed EUROWELD GROUP self-published BOCHU partnership description dated 20 October 2026, reproduced in the TECH INDUSTRY 2026 exhibitor catalogue. It specifies Lithuania, Latvia and Estonia and a broad BOCHU product/service scope. KAMITEKA's current public claim specifies KAMITEKA CZ wear-parts authorization for Czechia and Slovakia, plus a broader representative claim without fully specified territory/product scope. These claims may be complementary; BOCHU must confirm legal entities, countries, products, dates and exclusivity. TIGEMMA's official public pages identify the manufacturer and customer references but do not name KAMITEKA; KAMITEKA's TIGEMMA product catalogue remains a seller-side claim. Özgenç's dealer map remains inaccessible through text extraction. KAMITEKA's individual Özgenç and KIMLA project pages provide detailed but self-published installation records without named customers.",
            "verification_tasks": [
                "Request BOCHU written confirmation for KAMITEKA and EUROWELD GROUP separately, specifying legal entity, country, product line, authorization level, effective dates and exclusivity.",
                "Contact TIGEMMA using its official sales contact and ask whether KAMITEKA is an authorized reseller, project integrator, customer or independent catalogue seller; ask for country/product scope and effective dates.",
                "Inspect Özgenç's interactive dealer map network requests/data or obtain written manufacturer confirmation of any KAMITEKA appointment in Lithuania, Latvia or Estonia.",
                "Identify the end customer for the Latvia Özgenç OMRM 113 and Lithuania KIMLA BPF2131 project records; request customer-side confirmation, model/date and acceptance evidence.",
                "Do not promote any self-published relationship to manufacturer-confirmed until the manufacturer independently confirms it."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm BOCHU channel appointments and territorial/product scope",
                "description": "Obtain written BOCHU confirmation for KAMITEKA and EUROWELD GROUP. Record the contracting legal entity, countries, product families, service scope, effective dates and exclusivity separately.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Obtain TIGEMMA confirmation of KAMITEKA commercial status",
                "description": "Use TIGEMMA's official sales contact to distinguish authorized distributor, reseller, project integrator, customer or catalogue seller; record country/product scope and effective dates.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Resolve Özgenç official dealer map and KAMITEKA status",
                "description": "Inspect interactive map data or request direct manufacturer confirmation; current text extraction is inconclusive.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Identify customers for Özgenç and KIMLA 2024 project records",
                "description": "Seek customer-side confirmation and non-sensitive installation/acceptance evidence for the two named machine projects.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
