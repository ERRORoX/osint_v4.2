"""2025 financial indicator refresh for MB KAMITEKA from Lithuanian registry-derived sources."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_financial_risk_refresh_20261230-v1"


def load_kamiteka_financial_risk_refresh():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "MB KAMITEKA — FY2025 financial indicators: revenue decline, net loss and very thin reported equity",
            "entity_type": "financial_risk_indicator_secondary_registry_aggregation",
            "role": "Multiple Lithuanian company-information aggregators presenting data attributed to Registrų centras report MB KAMITEKA (company code 304256548) FY2025 sales revenue of EUR 3,129,638, down from EUR 3,341,371 in 2024 (-6.3%); net loss of EUR 104,347 versus net profit of EUR 17,873 in 2024; equity of EUR 3,934 at 31 December 2025; and total assets of EUR 994,058. A registry-derived profile also reports liabilities of EUR 990,124, implying liabilities/equity of approximately 251.7x and equity/assets of approximately 0.4%. These are material financial-risk indicators for commercial counterparty diligence, but the figures here are transcribed from secondary aggregators, not independently recalculated from the signed statutory accounts. The extreme leverage ratio is mechanically driven by the very low reported equity and should be checked against the original 2025 annual financial statements, notes, subsequent capital changes and any shareholder financing before drawing conclusions about liquidity, solvency or going-concern status. The company is still shown as registered/operating in the retrieved profiles; this is not evidence of insolvency or default.",
            "url": "https://rekvizitai.vz.lt/imone/kamiteka/apyvarta/",
            "excerpt": "FY2025: revenue EUR 3,129,638 (2024 EUR 3,341,371); pre-tax/net loss EUR 104,347; 2024 net profit EUR 17,873; equity EUR 3,934. Registry-derived profile reports total assets EUR 994,058 and liabilities EUR 990,124. Secondary aggregator attributes financial data to Registrų centras.",
            "confidence": "medium",
            "verification_status": "multiple_registry_derived_aggregators_agree_original_signed_annual_accounts_and_notes_pending",
            "relationship_type": "counterparty_financial_risk_indicator"
        },
        {
            "name": "MB KAMITEKA — cross-source corroboration of FY2025 revenue and loss",
            "entity_type": "financial_data_cross_check",
            "role": "A second Lithuanian company-data source reports the same FY2025 revenue of EUR 3,129,638 and net loss of EUR 104,347 for MB KAMITEKA, code 304256548, and attributes the information to Registrų centras. This corroborates the principal figures in the Rekvizitai turnover history. It is not a fully independent underlying data source if both aggregators rely on the same annual filing. Preserve the source lineage and obtain the original annual statement before treating this as audited verification.",
            "url": "https://raseiniuose.lt/imones/mb-kamiteka-304256548",
            "excerpt": "2025 revenue EUR 3,129,638; net loss EUR 104,347; equity EUR 3,934; assets EUR 994,058; source notes Registrų centras financial statements.",
            "confidence": "medium",
            "verification_status": "secondary_source_crosscheck_original_annual_statement_pending",
            "relationship_type": "financial_statement_cross_source_corroboration"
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
        "selected_categories": ["financials", "risk_indicators", "corporate_profile"],
        "summary": {
            "research_scope": "FY2025 financial indicator refresh using multiple Lithuanian company-information sources attributing data to Registrų centras",
            "checked_at": "2026-12-30",
            "classification": "The FY2025 profile shows revenue down 6.3% year over year, a net loss of EUR 104,347 after a small 2024 profit, and reported equity of only EUR 3,934 against total assets near EUR 994,058. This implies a very thin equity cushion and high balance-sheet leverage if the reported liability figure is accurate. It is a counterparty diligence risk flag, not proof of insolvency, payment default or going-concern failure. The original signed 2025 annual accounts and notes must be reviewed before any conclusion.",
            "verification_tasks": [
                "Retrieve the original FY2025 annual financial statement for MB KAMITEKA from the Lithuanian Centre of Registers and inspect balance sheet, income statement, cash flow, related-party balances, shareholder loans and notes.",
                "Check whether equity was subsequently restored or altered after 31 December 2025 through capital contribution, retained earnings adjustment or other corporate action.",
                "Review payment terms, trade-credit exposure and security/guarantees separately before using these figures in supplier/customer credit decisions."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Obtain original MB KAMITEKA FY2025 annual accounts",
                "description": "Retrieve the signed annual filing and notes from the Lithuanian Centre of Registers; verify revenue, loss, equity, liabilities, cash flow, related-party balances and subsequent events.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
