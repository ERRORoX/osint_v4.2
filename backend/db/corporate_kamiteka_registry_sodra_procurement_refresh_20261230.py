"""KAMITEKA FY2025 registry, SODRA temporal status and public procurement refresh."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_registry_sodra_procurement_refresh_20261230-v1"


def load_kamiteka_registry_sodra_procurement_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "MB KAMITEKA — FY2025 financial statements: registry-derived figures corroborated by Lietuvos TOP",
            "entity_type": "financial_statement_registry_data",
            "role": "Lietuvos TOP company profile, refreshed 29 December 2026, attributes the FY2025 annual financial statement and balance-sheet data to Registrų centras. It reports revenue EUR 3,129,638 (FY2024 EUR 3,341,371; -6.3%), pre-tax/net loss EUR 104,347, equity EUR 3,934, liabilities EUR 990,124 and assets EUR 994,058 at 31 December 2025. The reported liabilities/equity ratio is approximately 251.68x and equity/assets approximately 0.4%. The source explicitly identifies Registrų centras annual statements as the underlying source, but this research has not retrieved the signed filing, notes or accounting policies. These figures are a material counterparty-diligence signal, not proof of insolvency, default or going-concern failure. The original annual report and notes remain necessary to examine shareholder financing, related-party balances, cash flow and subsequent events.",
            "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
            "excerpt": "Lietuvos TOP profile (retrieved 29 Dec 2026; source: Registrų centras FY2025 annual financial statements): revenue EUR 3,129,638; FY2024 revenue EUR 3,341,371; net loss EUR 104,347; equity EUR 3,934; liabilities EUR 990,124; assets EUR 994,058. Original signed report and notes not retrieved.",
            "confidence": "medium",
            "verification_status": "registry_derived_figures_cross_checked_original_signed_filing_and_notes_not_retrieved",
            "relationship_type": "counterparty_financial_risk_indicator"
        },
        {
            "name": "MB KAMITEKA — SODRA overdue contribution status changed from EUR 13,547.30 on 17 Dec to none on 28 Dec 2026",
            "entity_type": "social_insurance_debt_temporal_status",
            "role": "The Lithuanian company profile's SODRA data block records overdue social-insurance contributions of EUR 13,547.30 as of 17 December 2026, with the same amount repeated by Okredo's profile. The updated Lietuvos TOP profile retrieved 29 December 2026 reports no overdue SODRA amount as of 28 December 2026. This is best represented as a time-bounded arrears event that appears cleared or otherwise no longer overdue by 28 December, rather than a current outstanding debt. The Okredo page still labels EUR 13,547.30 as debt using a 29 December company snapshot, but does not expose a sufficiently clear underlying debt snapshot date in the accessible text. Lietuvos TOP explains that SODRA's gross published amount may include amounts under an agreed payment schedule and that such amounts are deducted from the overdue figure. Accordingly, the most defensible current reading is: overdue amount reported on 17 Dec; no overdue amount reported on 28 Dec; gross debt/instalment-schedule status requires direct SODRA record confirmation.",
            "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
            "excerpt": "Lietuvos TOP SODRA block: overdue to SODRA EUR 13,547.30 as of 17 Dec 2026; updated status: none as of 28 Dec 2026. Okredo still displays EUR 13,547.30 as a debt in a profile retrieved 29 Dec 2026. TOP notes SODRA gross amounts can include agreed payment schedules, which are deducted from the overdue figure.",
            "confidence": "medium",
            "verification_status": "historical_arrears_and_later_no_overdue_status_reported_secondary_registry_aggregators_underlying_sodra_snapshot_confirmation_pending",
            "relationship_type": "historical_social_insurance_arrears_temporal_change"
        },
        {
            "name": "MB KAMITEKA — public procurement record footprint: 78 published contract records through August 2026",
            "entity_type": "public_procurement_supplier_record",
            "role": "Lietuvos TOP's company-code-matched summary reports 78 published Public Procurement Office (VPT) contract records for MB KAMITEKA, covering records dated 10 June 2019 through 17 August 2026. The profile states these are official VPT open-data records matched by exact supplier code 304256548, with coverage differing from the separate historical contract register and with amendments excluded. Examples include a 14 May 2026 contract record for laser-controlled machine tools and machining centres with Vilniaus kunigaikščio Gedimino progimnazija, published value EUR 13,612.50, and two 2026 precision-equipment repair/maintenance records for Vilnius University (EUR 95.59) and Vilnius Gediminas Technical University (EUR 410.80). The individual official dataset endpoints were linked from the registry profile but were inaccessible to the current web retrieval; therefore preserve these as registry-reported VPT records and not as independently inspected contract documents. The same profile separately reports three historical procurement contracts totalling approximately EUR 180,000, latest 17 August 2022; these are a distinct dataset and should not be added to the 78-record count.",
            "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
            "excerpt": "Lietuvos TOP reports 78 published VPT contract records matched by supplier code 304256548, dated 10 Jun 2019–17 Aug 2026. Examples: 14 May 2026 laser-controlled machine tools/machining centres, EUR 13,612.50; 30 Jun 2026 equipment testing/inspection maintenance, EUR 410.80; 17 Aug 2026 precision-equipment repair/maintenance, EUR 95.59. Separate historical Atn1 data: 3 contracts, approx. EUR 180k, latest 17 Aug 2022.",
            "confidence": "medium",
            "verification_status": "official_vpt_open_data_summary_company_code_matched_underlying_contract_records_not_individually_retrieved",
            "relationship_type": "public_sector_supplier_contract_activity"
        },
        {
            "name": "MB KAMITEKA — ownership and active trademark snapshot, 29 December 2026",
            "entity_type": "corporate_registry_ownership_and_ip_snapshot",
            "role": "Lietuvos TOP profile attributes its 29 December 2026 ownership snapshot to the JADIS participants register and reports one declared participant, described in aggregate as one Lithuanian natural person. The accessible open-data summary does not identify the participant by name or publish the ownership percentage. The same profile attributes trademark data to the Lithuanian Intellectual Property Office (LINTA) and reports one active mark, LeMans, registered in 2021. These records support a one-participant ownership count and an active LeMans trademark record, but not the identity or exact shareholding of the participant. Do not infer beneficial ownership beyond the published aggregate.",
            "url": "https://www.topimones.lt/en/registras/mb-kamiteka",
            "excerpt": "JADIS participant snapshot formed 1 Dec 2026 and retrieved 29 Dec 2026: one declared participant, one Lithuanian natural person; names/shares not published. LINTA data retrieved 28 Dec 2026: one active trademark, LeMans (2021).",
            "confidence": "medium",
            "verification_status": "registry_aggregator_reports_official_jadis_and_linta_data_person_identity_and_share_percentage_not_public_in_open_summary",
            "relationship_type": "ownership_and_intellectual_property_registry_facts"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "304256548", "LT100010424212"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "financial",
        "selected_categories": ["financials", "social_insurance", "public_procurement", "ownership", "intellectual_property"],
        "summary": {
            "research_scope": "FY2025 Registry-derived financial statement refresh, dated SODRA arrears status, VPT procurement footprint and JADIS/LINTA registry snapshots",
            "checked_at": "2026-12-30",
            "classification": "The FY2025 balance sheet remains a significant counterparty risk signal because reported equity is only EUR 3,934 against liabilities of EUR 990,124, but original statutory accounts and notes have not been obtained. A reported SODRA overdue amount of EUR 13,547.30 on 17 December 2026 is followed by a no-overdue status on 28 December 2026; do not present the amount as a current overdue debt. The company-code-matched VPT summary reports 78 published contract records through 17 August 2026, indicating a measurable public-sector supplier footprint, but individual contracts should be retrieved before transaction-level conclusions.",
            "verification_tasks": [
                "Order MB KAMITEKA FY2025 annual financial statement and accompanying notes through Registrų centras self-service; verify equity, liabilities, shareholder loans, related-party balances, cash flow and subsequent events.",
                "Retrieve direct SODRA daily debt snapshots for 17 December and 28 December 2026 and reconcile overdue amounts with any agreed payment schedule.",
                "Retrieve and inspect VPT contract records for supplier code 304256548, prioritising the 14 May 2026 machine-tools record and the two 2026 repair/maintenance records; capture buyer, contract value, procurement procedure, dates and amendments.",
                "Obtain the JADIS participant extract or paid registry document if the identity and ownership percentage of the sole participant are material to the investigation."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Obtain original MB KAMITEKA FY2025 annual accounts and notes",
                "description": "Registrų centras explains that copies of annual financial statements for MB entities are ordered through its self-service portal for a fee; use the free JAR search and red D document marker to identify the filing first, then order the FY2025 report and notes.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Reconcile KAMITEKA SODRA overdue balance and payment-schedule status",
                "description": "Compare SODRA daily debt snapshots for 17 Dec and 28 Dec 2026. The published profile reports EUR 13,547.30 overdue on 17 Dec and none on 28 Dec; clarify whether the later gross amount shown by another aggregator reflects an agreed payment schedule or stale data.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Retrieve underlying VPT contracts for KAMITEKA supplier code 304256548",
                "description": "Inspect the official VPT records behind the 78 company-code-matched published contracts, starting with the 14 May 2026 machine-tools record (EUR 13,612.50) and the two 2026 maintenance/repair records.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
}
