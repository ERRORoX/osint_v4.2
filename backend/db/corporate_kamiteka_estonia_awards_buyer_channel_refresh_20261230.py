"""Estonian industrial machinery awards and buyer/channel overlap refresh for MB KAMITEKA."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_estonia_awards_buyer_channel_refresh_20261230-v1"


def load_kamiteka_estonia_awards_buyer_channel_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "MB KAMITEKA — Oniar OÜ CNC press brake purchase award, Estonia, EUR 355,310 (June 2026)",
            "entity_type": "estonia_grant_beneficiary_purchase_award",
            "role": "The Estonian procurement-data mirror riigihanked.eu identifies MB KAMITEKA (Lithuanian code 304256548) as the awarded supplier to Oniar OÜ (registry code 10936116) for a CNC press brake, reference 309477, notice UUID 98488c89-49b5-4764-982b-15eb1ff256c2. Awarded 2 June 2026 at EUR 355,310; description includes delivery, installation, technical support and servicing. The notice expressly says this is a purchase procedure by a support beneficiary under Estonian Government Regulation No. 55, and that the Estonian Public Procurement Act requirements for procurement procedures do not apply; it should therefore be classified as a grant-beneficiary purchase/award record, not an ordinary public procurement procedure. The record says the purchase procedure is carried out under EU cohesion and internal security policy funds 2021–2027. The source is a data mirror referencing the Estonian Public Procurement Register; underlying procurement file and signed agreement have not been independently downloaded.",
            "url": "https://riigihanked.eu/tenders/8aba0418-ec6f-4fb8-b476-26014b597890-cnc-painutuspingi-ostmine-koos-transpordi-ja-paigalduse-ning-tehnilise-toe-ja-teenindusega-oniar-ou-10936116?lang=en",
            "excerpt": "Oniar OÜ (10936116) → MB KAMITEKA (304256548), reference 309477; awarded 2 Jun 2026; EUR 355,310; CNC press brake incl. delivery, installation, technical support and service. Notice states beneficiary purchase procedure under Government Regulation No. 55 and not subject to the Estonian Public Procurement Act procurement procedure rules; EU cohesion/internal security funds 2021–2027 context.",
            "confidence": "high",
            "verification_status": "award_and_value_reported_by_estonian_procurement_data_mirror_underlying_register_record_and_signed_contract_not_downloaded",
            "relationship_type": "estonia_grant_beneficiary_equipment_award"
        },
        {
            "name": "MB KAMITEKA — Sparker OÜ CNC Press Brake award, Estonia, EUR 194,400 (June 2026)",
            "entity_type": "estonia_procurement_award",
            "role": "The Estonian procurement-data mirror identifies MB KAMITEKA as awarded supplier to Sparker OÜ (registry code 12788418) for a CNC Press Brake, reference 306135, notice UUID e21e1022-f4dc-4852-9923-01f4a883573e. Awarded 4 June 2026 at EUR 194,400; six offers were received, the award criterion was lowest price (100%), and the record states EU funding and a current contract. A company-registry-derived profile for Sparker separately lists a 2025 EUR 304,000 fiber-laser contract with UAB EUROWELD GROUP as supplier. This is a notable same-buyer / different-supplier commercial footprint: EUROWELD in 2025 and KAMITEKA in 2026. It is not evidence that the companies are affiliated, coordinated, subcontractors, or exclusive channels. Underlying procurement register documents and the actual machine make/model are not available in the reviewed record.",
            "url": "https://riigihanked.eu/tenders/e21e1022-f4dc-4852-9923-01f4a883573e-cnc-press-brake-sparker-ou-12788418",
            "excerpt": "Sparker OÜ (12788418) → MB KAMITEKA (304256548), reference 306135; awarded 4 Jun 2026; EUR 194,400; six offers; lowest price 100%; EU-funded; current contract. Separate Sparker registry profile lists a 16 Jul 2025 EUR 304,000 fiber-laser sale contract with EUROWELD GROUP UAB.",
            "confidence": "high",
            "verification_status": "award_value_and_bid_count_reported_by_estonian_procurement_data_mirror_buyer_registry_profile_cross_reference_underlying_signed_contract_not_downloaded",
            "relationship_type": "estonia_equipment_award_and_cross_supplier_buyer_overlap_lead"
        },
        {
            "name": "MB KAMITEKA — Osaühing Top Steel 6kW fiber laser award, Estonia, EUR 138,500 (July 2026)",
            "entity_type": "estonia_procurement_award",
            "role": "The Estonian procurement-data mirror identifies MB KAMITEKA as awarded supplier to Osaühing Top Steel (registry code 11874699) for a closed-type 6 kW fiber laser cutting machine with 3000 × 1500 mm working area, reference 310931, notice UUID c40b93d2-e724-417b-8914-72bce632f1cf. Awarded 1 July 2026; contract value EUR 138,500; four offers were received; lowest price was the 100% award criterion; the record identifies an in-force framework agreement without reopening competition and EU funding. The linked Estonian Public Procurement Register opens only a JavaScript-required shell in the current retrieval, so the tender documents, supplier's detailed offer, machine manufacturer/model and executed framework agreement have not been inspected.",
            "url": "https://riigihanked.eu/tenders/aae48a18-4995-47f3-8c2d-34e2441fc32f-6kw-fiber-laser-cutting-machine-osauhing-top-steel-11874699?lang=en",
            "excerpt": "Osaühing Top Steel (11874699) → MB KAMITEKA (304256548), reference 310931; awarded 1 Jul 2026; EUR 138,500; 6 kW closed fiber laser, 3000 × 1500 mm; four offers; lowest price 100%; in-force framework agreement; EU funding.",
            "confidence": "high",
            "verification_status": "award_and_value_reported_by_estonian_procurement_data_mirror_official_register_linked_but_javascript_shell_prevented_document_review",
            "relationship_type": "estonia_framework_agreement_equipment_award"
        },
        {
            "name": "MB KAMITEKA — osaühing Palmet CNC Fiber Laser Cutting Machine agreement, Estonia, 14 September 2026; amount not disclosed in accessible record",
            "entity_type": "estonia_procurement_award_value_unavailable",
            "role": "The Estonian procurement-data mirror identifies MB KAMITEKA as the awarded supplier/contract receiver for osaühing Palmet (registry code 10298383) for a CNC Fiber Laser Cutting Machine, reference 312785, notice UUID d0cf260d-b998-4ed7-a5bf-96323972c5e4. The record says the agreement was concluded 14 September 2026 and describes a new CNC fiber laser machine together with all equipment and services required for full installation, setup, commissioning, training and operational readiness. The accessible notice does not disclose an award value. A separate Palmet company profile identifies the contract number SUT-IS2026083101 and MB KAMITEKA as the contract receiver but also shows no amount. Do not assign a value or assume it is included in the EUR 688,210 aggregate reported for three other Estonian awards.",
            "url": "https://riigihanked.eu/tenders/c0d1b082-fbd3-4181-8bec-3866808637ff-cnc-fiber-laser-cutting-machine-osauhing-palmet-10298383",
            "excerpt": "osaühing Palmet (10298383) → MB KAMITEKA, reference 312785; agreement concluded 14 Sep 2026; contract no. SUT-IS2026083101; new CNC fiber laser with installation, setup, commissioning and training; award value not disclosed in accessible record.",
            "confidence": "high",
            "verification_status": "buyer_supplier_and_agreement_date_reported_by_estonian_procurement_data_mirror_and_buyer_registry_profile_value_not_published",
            "relationship_type": "estonia_cnc_laser_equipment_agreement_value_unavailable"
        },
        {
            "name": "MB KAMITEKA — Estonia award portfolio snapshot: four contracts with three disclosed awards totalling EUR 688,210",
            "entity_type": "cross_border_sales_portfolio_summary",
            "role": "Aperlena's Estonia supplier profile, with figures dated 28 November 2026, reports four Estonian buyer contracts for MB KAMITEKA totalling EUR 688,210 across four buyers: Oniar OÜ, Sparker OÜ, Osaühing Top Steel and osaühing Palmet. The three individually disclosed award values are EUR 355,310 (Oniar), EUR 194,400 (Sparker) and EUR 138,500 (Top Steel), which sum exactly to EUR 688,210. The Palmet agreement is separately visible but its amount is not published in the accessible record. Therefore the aggregate appears to be the sum of the three disclosed values and should not be interpreted as including an additional undisclosed Palmet amount. This is a secondary aggregation of Estonian procurement records; the individual tender pages and Palmet registry profile provide cross-checks for the listed relationships.",
            "url": "https://aperlena.com/en/companies/mb-kamiteka-ee",
            "excerpt": "Aperlena supplier profile (figures as of 28 Nov 2026): 4 Estonian contracts, 4 buyers, EUR 688,210 total. Named buyers: Oniar OÜ, Sparker OÜ, Osaühing Top Steel, osaühing Palmet. Three published values sum to EUR 688,210; Palmet value not shown.",
            "confidence": "medium",
            "verification_status": "secondary_procurement_aggregation_cross_checked_against_three_individual_award_records_fourth_award_value_unavailable",
            "relationship_type": "estonia_cross_border_sales_portfolio"
        },
        {
            "name": "Sparker OÜ — prior EUR 304,000 fiber laser contract with EUROWELD GROUP UAB (July 2025), followed by MB KAMITEKA CNC press-brake award (June 2026)",
            "entity_type": "buyer_supplier_history_cross_reference",
            "role": "Sparker OÜ's Estonian company-registry-derived profile lists a 16 July 2025 contract, reference 294995, for a Fiber Laser Cutting Machine, value EUR 304,000, with UAB EUROWELD GROUP as contractor; the same profile lists a 4 June 2026 CNC Press Brake contract, reference 306135, value EUR 194,400, with MB KAMITEKA as contractor. This establishes that both companies appear as suppliers to the same Estonian buyer in different equipment transactions at different dates. The product categories differ and the records do not establish any corporate connection, joint bidding, subcontracting, agency, referral, exclusivity or conflict. Preserve as a buyer-channel overlap lead only.",
            "url": "https://regia.ee/en/entity/12788418-sparker-ou",
            "excerpt": "Sparker OÜ registry-derived procurement table: 04 Jun 2026, reference 306135, CNC Press Brake, MB KAMITEKA contractor, EUR 194,400; 16 Jul 2025, reference 294995, Fiber Laser Cutting Machine, EUROWELD GROUP UAB contractor, EUR 304,000.",
            "confidence": "medium",
            "verification_status": "buyer_registry_profile_cross_reference_underlying_two_signed_contracts_not_retrieved_no_corporate_or_coordination_link_inferred",
            "relationship_type": "shared_customer_different_equipment_suppliers_nonexclusive_lead"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "304256548", "LT100010424212", "Oniar OÜ", "10936116", "Sparker OÜ", "12788418", "Osaühing Top Steel", "11874699", "osaühing Palmet", "10298383", "UAB EUROWELD GROUP"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "procurement",
        "selected_categories": ["estonia_procurement", "cross_border_sales", "buyer_supplier_history", "commercial_channel_overlap"],
        "summary": {
            "research_scope": "Estonian industrial machinery awards and buyer/supplier history involving MB KAMITEKA",
            "checked_at": "2026-12-30",
            "classification": "Four Estonian buyer relationships are reported in 2026: Oniar OÜ (EUR 355,310), Sparker OÜ (EUR 194,400), Osaühing Top Steel (EUR 138,500), and osaühing Palmet (agreement dated 14 Sep 2026, amount not visible). The three disclosed values sum to EUR 688,210, matching the secondary portfolio aggregate; do not add an assumed value for Palmet. Oniar is expressly a support-beneficiary purchase procedure outside the ordinary Estonian Public Procurement Act procedure rules. Sparker's prior 2025 EUR 304,000 fiber-laser purchase from EUROWELD GROUP UAB and its 2026 CNC press-brake purchase from KAMITEKA establish a shared-buyer lead, not a relationship between the suppliers.",
            "verification_tasks": [
                "Download Estonian Public Procurement Register tender files for references 309477, 306135 and 310931, plus Palmet reference 312785 / contract SUT-IS2026083101; extract signed contracts, machine brand/model, payment milestones, delivery/acceptance and amendments.",
                "Verify whether Oniar OÜ's EUR 355,310 support-beneficiary purchase has been completed and whether EU grant funding was paid; do not treat the award as cash received by KAMITEKA.",
                "Obtain Sparker OÜ's 2025 EUROWELD and 2026 KAMITEKA signed contracts to determine equipment scope, delivery dates and whether any disclosed subcontracting exists; do not infer a supplier relationship without documents.",
                "Check whether the Palmet amount is intentionally withheld or merely omitted from the mirror's open-data extract."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Retrieve Estonian tender documents and signed contracts for four KAMITEKA awards",
                "description": "Prioritise Oniar ref. 309477 (EUR 355,310; grant-beneficiary purchase), Sparker ref. 306135 (EUR 194,400), Top Steel ref. 310931 (EUR 138,500), and Palmet ref. 312785 / agreement SUT-IS2026083101 (amount unavailable). Verify contract execution, machine make/model, delivery, acceptance and amendments.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Investigate Sparker OÜ shared-buyer supplier history",
                "description": "Sparker's registry-derived profile lists EUROWELD GROUP UAB as supplier for a 2025 EUR 304,000 fiber-laser contract and MB KAMITEKA for a 2026 EUR 194,400 CNC press-brake contract. Obtain both contracts and test for any documentary subcontracting or agency link; currently there is no evidence of affiliation or coordination.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
