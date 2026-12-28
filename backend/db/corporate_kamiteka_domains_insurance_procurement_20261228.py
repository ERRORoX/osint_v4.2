"""Source-backed KAMITEKA domain, legal-entity, insurance and B2G findings.
The fixed run ID and preflight check make this import safe across restarts.
"""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka-domains-insurance-procurement-20261228-v1"


def load_kamiteka_domains_insurance_procurement():
    with get_db() as conn:
        already_loaded = conn.execute(
            "SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)
        ).fetchone()
    if already_loaded:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": [
            "MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.",
            "KAMITEKA Middle East", "PROFILE-CNC"
        ],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "scope": "partners",
        "status": "completed",
        "summary": {
            "research_scope": "domains_legal_entities_insurance_public_procurement",
            "checked_at": "2026-12-28",
            "domain_network": [
                "kamiteka.eu — primary Lithuanian corporate site",
                "kamiteka.cz — Czech commercial site; privacy policy names MB KAMITEKA as controller, while public Czech company-register aggregators identify a separate KAMITEKA CZ s.r.o. legal entity",
                "kamiteka.com — KAMITEKA Middle East site and UAE contact location; company describes UAE branch inaugurated in 2023, but UAE legal entity details remain unverified",
                "profile-cnc.eu — specialist PVC/aluminium window machinery site with MB KAMITEKA name, Vilnius address and matching kamiteka.eu contacts"
            ],
            "insurance": "KAMITEKA's own About page states that company activities are covered by liability insurance from If Insurance. This is a company-published statement; policy number, insured legal entity, coverage, limit and validity dates were not disclosed.",
            "procurement_metric_correction": "The user-supplied figure of 54 procurement participations/contracts is not independently substantiated in the reviewed sources. A more recent VPT/data.gov.lt-derived aggregator reports 75 contract records for 2019-2026 and 46 contracting authorities. These are contract records, not 75 tender wins or 75 unique clients. Coverage may be incomplete where supplier codes are missing. Scoris displays a current-year subset and explicitly says its procurement-data retrieval/display is being tested.",
            "procurement_examples": "A 2021 CVPP protocol lists MB KAMITEKA (304256548) as a bidder ranked second, not the winner. VPT-derived records list 2022 equipment contracts and 2026 small-value supply/service records. Individual roles must be preserved per record.",
            "legal_structure_caution": "KAMITEKA CZ s.r.o. (IČO 08578508) is a distinct Czech legal entity, and public register aggregators list Ivan Savickij as its managing director. Shared management, brand and web contacts indicate an association, but do not by themselves prove ownership or subsidiary control by MB KAMITEKA. UAE branch/legal entity also requires registry confirmation."
        },
        "sources": [
            {
                "name": "KAMITEKA official website — primary domain and insurance statement",
                "ok": True,
                "url": "https://kamiteka.eu/about-us",
                "results": [
                    {
                        "name": "kamiteka.eu",
                        "entity_type": "primary_corporate_domain",
                        "role": "Primary public corporate website for MB KAMITEKA; publishes Vilnius contact details and company profile.",
                        "confidence": "high",
                        "verification_status": "official_company_domain",
                        "relationship_type": "primary_digital_presence",
                        "url": "https://kamiteka.eu/about-us",
                        "excerpt": "The official KAMITEKA website identifies the business as KAMITEKA, gives its Vilnius contact details and presents its corporate profile."
                    },
                    {
                        "name": "If Insurance",
                        "entity_type": "liability_insurance_provider",
                        "role": "KAMITEKA states that its company activities are covered by liability insurance from If Insurance. This confirms the public company statement, not the underlying policy terms or insurer-side confirmation.",
                        "confidence": "medium",
                        "verification_status": "company_statement_only",
                        "relationship_type": "civil_liability_insurance",
                        "url": "https://kamiteka.eu/about-us",
                        "excerpt": "KAMITEKA's About page states: 'Company’s activities are covered by liability insurance from If Insurance.' No policy number, insured legal entity, coverage limit, exclusions or policy validity period is shown on the page."
                    }
                ]
            },
            {
                "name": "KAMITEKA official Czech site and privacy policy",
                "ok": True,
                "url": "https://kamiteka.cz/",
                "results": [
                    {
                        "name": "kamiteka.cz",
                        "entity_type": "regional_commercial_domain",
                        "role": "Czech-language and Czech-market KAMITEKA commercial site; publishes machinery, service and showroom information. The site's privacy policy identifies MB KAMITEKA as data controller, but third-party company directories separately identify KAMITEKA CZ s.r.o.; legal operator and data-controller wording require reconciliation.",
                        "confidence": "high",
                        "verification_status": "official_domain_association_legal_operator_review",
                        "relationship_type": "regional_digital_presence",
                        "url": "https://kamiteka.cz/privacy_policy",
                        "excerpt": "The KAMITEKA CZ site presents Czech-market machine sales and service. Its privacy policy names MB Kamiteka, ID 304256548, as controller, while public Czech register aggregators identify KAMITEKA CZ s.r.o., IČO 08578508, as a separate legal person."
                    },
                    {
                        "name": "KAMITEKA CZ s.r.o. — Czech legal entity",
                        "entity_type": "associated_legal_entity_candidate",
                        "role": "Separate Czech s.r.o. registered under IČO 08578508, DIČ CZ08578508, file C 321333, Municipal Court in Prague; public register-derived sources list Ivan Savickij as managing director. Association with MB KAMITEKA is indicated by the KAMITEKA name, kamiteka.cz site and common management, but shareholding/control has not been established.",
                        "confidence": "high",
                        "verification_status": "registry_aggregator_identity_common_control_unverified",
                        "relationship_type": "common_management_and_brand_association",
                        "url": "https://www.podnikatel.cz/rejstrik/kamiteka-cz-s-r-o-08578508/",
                        "excerpt": "The company-register-derived profile identifies KAMITEKA CZ s.r.o., IČO 08578508, registered 3 October 2019, registered office Malešická 2855/2b, Praha 3, file C 321333, and Ivan Savickij as jednatel. This is a separate Czech legal person; no ownership link to MB KAMITEKA is established by the cited record."
                    }
                ]
            },
            {
                "name": "KAMITEKA Middle East official domain and contacts",
                "ok": True,
                "url": "https://kamiteka.com/contacts",
                "results": [
                    {
                        "name": "kamiteka.com",
                        "entity_type": "regional_commercial_domain",
                        "role": "KAMITEKA Middle East digital presence with UAE address in SAIF Zone, CEO Ivan Savickij and sales manager contact. KAMITEKA's own site says the Group inaugurated a UAE branch in 2023; UAE legal registration details have not been independently established.",
                        "confidence": "high",
                        "verification_status": "company_published_regional_presence_legal_entity_unverified",
                        "relationship_type": "regional_branch_or_group_presence",
                        "territory": "United Arab Emirates / Gulf region",
                        "url": "https://kamiteka.com/contacts",
                        "excerpt": "The official KAMITEKA Middle East contacts page identifies the location as UAE, SAIF Zone, T5-060 and lists CEO Ivan Savickij and sales manager Muhammad Atif Hafeez. KAMITEKA's About page says the Group inaugurated its UAE branch in 2023; the precise UAE legal entity name and registration number are not disclosed in the cited pages."
                    }
                ]
            },
            {
                "name": "PROFILE-CNC official specialist website and contacts",
                "ok": True,
                "url": "https://profile-cnc.eu/contacts",
                "results": [
                    {
                        "name": "profile-cnc.eu",
                        "entity_type": "specialist_product_domain",
                        "role": "Specialist digital sales channel for PVC and aluminium window machinery. Its contact page explicitly identifies MB KAMITEKA and publishes the Vilnius Savanoriu pr. 151 address, info@kamiteka.eu and personnel using @kamiteka.eu email addresses.",
                        "confidence": "high",
                        "verification_status": "official_company_association_by_matching_contacts",
                        "relationship_type": "specialist_product_site_or_subbrand",
                        "url": "https://profile-cnc.eu/contacts",
                        "excerpt": "The page identifies MB KAMITEKA at Vilnius, Savanorių pr. 151, 03150, with phone +370 633 33382 and info@kamiteka.eu; listed sales/project/service personnel use kamiteka.eu email addresses. This strongly associates the domain with MB KAMITEKA's commercial operation."
                    }
                ]
            },
            {
                "name": "KAMITEKA Middle East About page — UAE branch claim",
                "ok": True,
                "url": "https://kamiteka.com/about-us",
                "results": [
                    {
                        "name": "KAMITEKA UAE branch — company-published claim",
                        "entity_type": "regional_branch_claim",
                        "role": "KAMITEKA Group states that it inaugurated its branch in the UAE in 2023. The claim supports a company-published regional branch presence, but does not identify the registered UAE legal entity.",
                        "confidence": "medium",
                        "verification_status": "company_statement_legal_identity_unverified",
                        "relationship_type": "regional_branch_presence",
                        "territory": "United Arab Emirates",
                        "url": "https://kamiteka.com/about-us",
                        "excerpt": "The KAMITEKA Middle East website states: 'In 2023, Kamiteka Group inaugurated its branch in the UAE.' The page does not disclose the branch's legal entity name, licence number or registered owner."
                    }
                ]
            },
            {
                "name": "VPT open procurement data — MB KAMITEKA contract records",
                "ok": True,
                "url": "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
                "results": [
                    {
                        "name": "MB KAMITEKA — 75 VPT contract records, 2019-2026",
                        "entity_type": "public_procurement_activity_summary",
                        "role": "VPT/data.gov.lt-derived aggregation reports 75 published contract records linked to company code 304256548, across 46 contracting authorities, dated 2019-06-10 to 2026-08-17. This is a count of published contract records, not tender wins or unique customers; records can be incomplete where supplier codes are absent.",
                        "confidence": "medium",
                        "verification_status": "official_open_data_aggregator_summary",
                        "relationship_type": "public_sector_supplier_activity",
                        "url": "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
                        "excerpt": "The VPT/data.gov.lt-derived page reports 75 contract records for MB Kamiteka, company code 304256548, and 46 contracting authorities, with records dated 2019-06-10 through 2026-08-17. The source notes these are identified records, not all company contracts; some contracts may be missing when the contracting authority publishes no supplier code."
                    },
                    {
                        "name": "Visaginas vocational training centre — CNC lathe contract, 2022",
                        "entity_type": "public_procurement_contract",
                        "role": "VPT-derived contract record for CNC lathe purchase, dated 2022-08-17, contract no. 3ESF3-7, CVP IS record ID 2005622041, published value €86,986.90. Supplier identity should be checked against the underlying VPT dataset record before attributing a final award.",
                        "confidence": "medium",
                        "verification_status": "vpt_open_data_aggregator_record",
                        "relationship_type": "public_sector_equipment_supply",
                        "url": "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
                        "excerpt": "The VPT-derived contract list attributes a CNC lathe procurement to MB KAMITEKA, buyer Visagino technologijos ir verslo profesinio mokymo centras, dated 2022-08-17, contract no. 3ESF3-7, CVP IS record ID 2005622041, value €86,986.90."
                    },
                    {
                        "name": "Visaginas vocational training centre — laser CNC cutting/engraving machine contract, 2022",
                        "entity_type": "public_procurement_contract",
                        "role": "VPT-derived contract record dated 2022-07-20, contract no. 3ESF3-6, CVP IS record ID 2005588425, published value €85,426.00. Supplier identity and award role should be reconciled with the underlying VPT dataset record.",
                        "confidence": "medium",
                        "verification_status": "vpt_open_data_aggregator_record",
                        "relationship_type": "public_sector_equipment_supply",
                        "url": "https://www.topimones.lt/registras/mb-kamiteka/viesieji-pirkimai",
                        "excerpt": "The VPT-derived contract list attributes a laser CNC metal cutting/engraving machine procurement to MB KAMITEKA, buyer Visagino technologijos ir verslo profesinio mokymo centre, dated 2022-07-20, contract no. 3ESF3-6, CVP IS record ID 2005588425, value €85,426.00."
                    },
                    {
                        "name": "Vilnius Gediminas Technical University — 2026 equipment repair and maintenance record",
                        "entity_type": "public_procurement_contract",
                        "role": "VPT CVPP API-derived record dated 2026-06-30, contract no. KM 25163, CVP IS record ID 1676105874, CPV 50410000-2, published value €410.80. This is a repair/maintenance service record, not a machinery supply contract.",
                        "confidence": "medium",
                        "verification_status": "vpt_cvpp_api_record_aggregated",
                        "relationship_type": "public_sector_service_contract",
                        "url": "https://www.topimones.lt/registras/mb-kamiteka",
                        "excerpt": "The MB KAMITEKA profile lists a CVPP_2026_API record for Vilniaus Gedimino technikos universitetas: equipment measuring/testing/inspection repair and maintenance services, 2026-06-30, contract KM 25163, record ID 1676105874, value €410.80."
                    },
                    {
                        "name": "Vilnius Duke Gediminas Progymnasium — 2026 machine supply record",
                        "entity_type": "public_procurement_contract",
                        "role": "VPT CVPP API-derived record dated 2026-05-14, contract no. SUT-260327-AP01, CVP IS record ID 2008169856, CPV 42620000-8, published value €13,612.50. Supplier identity is associated with MB KAMITEKA in the VPT-derived company profile.",
                        "confidence": "medium",
                        "verification_status": "vpt_cvpp_api_record_aggregated",
                        "relationship_type": "public_sector_equipment_supply",
                        "url": "https://www.topimones.lt/registras/mb-kamiteka",
                        "excerpt": "The profile lists a CVPP_2026_API record for Vilniaus kunigaikščio Gedimino progimnazija: turning, drilling and milling machines, 2026-05-14, contract SUT-260327-AP01, record ID 2008169856, value €13,612.50."
                    }
                ]
            },
            {
                "name": "CVPP official procurement protocol — 2021 tender participation",
                "ok": True,
                "url": "https://cvpp.eviesiejipirkimai.lt/ReportsOrProtocol/Details/2021-693117?formTypeId=1",
                "results": [
                    {
                        "name": "MB KAMITEKA — 2021 machine tender participation, ranked second",
                        "entity_type": "public_procurement_bid_participation",
                        "role": "Official CVPP protocol identifies Kamiteka, code 304256548, as a bidder for a machine procurement (CPV 42600000-2). Its bid was €78,940.40 and ranked second; RS Finance ranked first at €65,219. This is participation, not a contract award to KAMITEKA.",
                        "confidence": "high",
                        "verification_status": "official_cvpp_protocol",
                        "relationship_type": "public_tender_bidder",
                        "url": "https://cvpp.eviesiejipirkimai.lt/ReportsOrProtocol/Details/2021-693117?formTypeId=1",
                        "excerpt": "The official CVPP protocol lists Kamiteka (304256548) among bidders. In the decision ranking, RS Finance is first with €65,219.00 and Kamiteka is second with €78,940.40."
                    }
                ]
            },
            {
                "name": "Scoris procurement page — limited current-year snapshot and data caveat",
                "ok": True,
                "url": "https://scoris.lt/en/imone/304256548/viesieji-pirkimai",
                "results": [
                    {
                        "name": "Scoris 2026 public procurement snapshot — not the lifetime total",
                        "entity_type": "procurement_data_coverage_caveat",
                        "role": "Scoris page currently displays a 2026 subset with 9 contracts and states that procurement data retrieval/display is being tested and only the 10 largest contracts are displayed. It cannot substantiate or refute a multi-year total of 54 by itself.",
                        "confidence": "high",
                        "verification_status": "source_scope_and_coverage_caveat",
                        "relationship_type": "procurement_data_quality_note",
                        "url": "https://scoris.lt/en/imone/304256548/viesieji-pirkimai",
                        "excerpt": "Scoris states it is testing public procurement data retrieval, display and quality; the page has year filters and says only the 10 largest contracts are displayed. The visible page is a 2026 subset (9 contracts), not a lifetime total."
                    }
                ]
            }
        ]
    }
    return save_research_report(report)
