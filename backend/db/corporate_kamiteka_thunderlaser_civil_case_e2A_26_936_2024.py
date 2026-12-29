"""Primary-source Lithuanian court judgment concerning MB KAMITEKA and a THUNDERLASER NOVA51-130 sale."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_thunderlaser_civil_case_e2A_26_936_2024-v1"


def load_kamiteka_thunderlaser_civil_case():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    judgment_url = "https://liteko.teismai.lt/viesasprendimupaieska/tekstas.aspx?id=bc71693d-3fd0-447b-9671-5e01635c1f80"
    findings = [
        {
            "name": "MB KAMITEKA — Vilnius Regional Court appellate judgment in civil case e2A-26-936/2024: THUNDERLASER NOVA51-130 sale rescinded and EUR 10,150 refund ordered",
            "entity_type": "court_judgment_adverse_commercial_dispute",
            "role": "The published judgment of the Vilnius Regional Court dated 11 January 2024 identifies MB KAMITEKA (304256548) as defendant/appellant and IĮ Laukinis ragas (304218437) as claimant. The dispute concerned a THUNDERLASER NOVA51-130 laser cutting/engraving machine sold under a 7 April 2021 contract for EUR 10,150. The court records repeated complaints and service interventions, replacement of the first machine with another unit, continued malfunction, and a specialist examination reporting that the machine did not cut to the recommended parameters and could deviate from the programmed path. The appellate court found that the defects were material, that the machine could not be properly used for its intended purpose, that KAMITEKA had not proved the defects were caused by the buyer's misuse, and that repeated repairs had not restored proper operation. The court upheld termination of the sale contract and ordered restitution: KAMITEKA must repay EUR 10,150 plus 6% annual interest from 18 January 2023 until full payment, reimburse EUR 1,170.84 first-instance costs and EUR 800 appellate costs; the buyer must return machine serial number 2122588-5 to KAMITEKA. This is a specific adjudicated dispute involving one machine and one customer. It does not establish a general defect rate, current product quality, intent, fraud or misconduct across other transactions. The judgment is a primary judicial source.",
            "url": judgment_url,
            "excerpt": "Vilnius Regional Court, civil case e2A-26-936/2024, judgment dated 11 Jan 2024: sale contract for THUNDERLASER NOVA51-130 (7 Apr 2021; EUR 10,150) terminated; appellate court found material defects persisted despite repair/replacement and KAMITEKA did not prove buyer misuse. Order: refund EUR 10,150 plus 6% annual interest from 18 Jan 2023, EUR 1,170.84 first-instance costs and EUR 800 appellate costs; machine s/n 2122588-5 returned to KAMITEKA.",
            "confidence": "high",
            "verification_status": "primary_published_appellate_court_judgment_reviewed_full_reasoning_and_disposition",
            "relationship_type": "adverse_civil_judgment_product_quality_and_contract_rescission"
        },
        {
            "name": "MB KAMITEKA — judicial findings on warranty, service response and machine documentation in THUNDERLASER dispute",
            "entity_type": "court_record_operational_service_and_warranty_findings",
            "role": "In the same appellate judgment, the court describes a two-year warranty on the machine and shorter warranty periods for the laser source/other parts; several service visits and replacement of parts did not resolve the reported problems. The court noted that the buyer had been given operating instructions in a foreign language and that the recommended cutting-parameter table was not a guarantee of actual performance. The court also recorded that KAMITEKA disputed the expert report and argued that buyer maintenance/use caused the defects, but the appellate court rejected the appeal and found the buyer's evidence of persistent malfunction sufficient. These are findings and procedural positions in this individual case; distinguish judicial findings from the defendant's contested arguments and do not generalize to all products or service work.",
            "url": judgment_url,
            "excerpt": "Judgment paras. 141–158 and 265–312: two-year machine warranty discussed; repeated repair visits and part replacements; operating instruction supplied in a foreign language; specialist report on persistent malfunction; court rejected KAMITEKA's appeal and found no proof that buyer misuse caused the defects.",
            "confidence": "high",
            "verification_status": "primary_published_appellate_judgment_reviewed_claims_and_court_findings_separated",
            "relationship_type": "judicially_recorded_warranty_and_after_sales_service_issue"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "304256548", "LT100010424212", "IĮ Laukinis ragas", "304218437", "THUNDERLASER NOVA51-130", "Thunder Laser"],
        "identity": {
            "legal_name": "MB KAMITEKA",
            "brand_name": "KAMITEKA",
            "registration_number": "304256548",
            "tax_id": "LT100010424212",
            "jurisdiction": "LT"
        },
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "legal",
        "selected_categories": ["litigation", "commercial_disputes", "product_quality", "warranty", "after_sales_service"],
        "summary": {
            "research_scope": "Primary-source review of the full published appellate judgment in Vilnius Regional Court civil case e2A-26-936/2024",
            "checked_at": "2026-12-30",
            "classification": "A materially adverse civil judgment exists concerning one 2021 THUNDERLASER NOVA51-130 sale. The appellate court upheld rescission, repayment of EUR 10,150 with interest and legal costs, and return of the machine to KAMITEKA. The court's reasoning addressed persistent machine malfunction, unsuccessful repair/replacement efforts, warranty and instructions, and the absence of proof that buyer misuse caused the defects. This is a single historical case and must not be extrapolated into a general product failure rate or allegation of systemic misconduct.",
            "verification_tasks": [
                "Check whether the judgment became final and whether the refund, interest and legal costs were actually paid; the judgment itself does not prove execution.",
                "Search Lithuanian enforcement, subsequent appeal/cassation and later proceedings linked to case e2A-26-936/2024 and the parties.",
                "Check whether the returned THUNDERLASER machine was resold, repaired or otherwise disposed of; do not assume the disposition.",
                "Review whether this case is isolated or part of a broader pattern by searching additional published judgments involving MB KAMITEKA and its registration code."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Verify enforcement and final payment in case e2A-26-936/2024",
                "description": "The appellate judgment orders repayment of EUR 10,150, 6% annual interest from 18 Jan 2023 until full payment, EUR 1,170.84 first-instance costs and EUR 800 appellate costs, against return of machine s/n 2122588-5. Obtain enforcement/payment evidence or later court records; do not assume the order was unpaid or paid.",
                "priority": "high",
                "status": "pending"
            },
            {
                "title": "Check for additional KAMITEKA product-quality and warranty litigation",
                "description": "Search Lithuanian public court decisions by MB KAMITEKA, code 304256548, and distinguish commercial product-quality cases from unrelated disputes. Record only primary judgments and avoid extrapolating a pattern from a single case.",
                "priority": "medium",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
