"""Cross-check BOCHU partner claims and parallel Baltic channel lead."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_bochu_baltic_channel_crosscheck_20261230-v1"


def load_kamiteka_bochu_baltic_channel_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "BOCHU official global contact page — listed offices do not include KAMITEKA or a Baltic office",
            "entity_type": "manufacturer_primary_source_channel_check",
            "role": "BOCHU's official contact page lists its Shanghai headquarters, several China offices and international offices in Brazil, India, Italy, South Korea, Turkey, the USA, Vietnam and South Africa. The page does not list KAMITEKA or a Baltic office in the accessible text. BOCHU's contact page is not presented as a complete distributor register, so the absence of KAMITEKA from this page is not proof that no authorization exists. It does establish that direct manufacturer-side confirmation has not yet been obtained from a public official partner listing; contact BOCHU directly for exact territory, product scope and effective dates.",
            "url": "https://www.bochu.com/contactus_en/",
            "excerpt": "Official BOCHU contact page lists headquarters and worldwide offices including Brazil, India, Italy, South Korea, Turkey, USA, Vietnam and South Africa; no KAMITEKA/Baltic office appears in the accessible list.",
            "confidence": "medium",
            "verification_status": "official_manufacturer_contact_page_review_no_partner_directory_confirmation",
            "relationship_type": "bochu_official_channel_check_inconclusive"
        },
        {
            "name": "EUROWELD GROUP — parallel self-published BOCHU partnership claim for Lithuania, Latvia and Estonia (October 2026)",
            "entity_type": "third_party_company_published_partner_claim",
            "role": "EUROWELD GROUP UAB published a dated article on 20 October 2026 stating it entered an official partnership with Shanghai BOCHU Electronic Technology Co., Ltd. and presents itself as an official BOCHU partner in Lithuania, Latvia and Estonia. The article describes BOCHU laser-head, FSCUT control-system and software sales/service. This is an independent third-party company's own claim, not a BOCHU-hosted appointment record or contract. It is a relevant parallel/overlapping market-channel lead because KAMITEKA also claims BOCHU representative status; the apparent overlap may be compatible if product lines, customer segments, reseller tiers or dates differ. Do not label this a conflict or exclusivity breach without manufacturer confirmation.",
            "url": "https://en.euroweldgroup.lt/post/bochu-partner-in-baltics",
            "excerpt": "EUROWELD GROUP article dated 20 October 2026: 'entered into an official partnership' with Shanghai BOCHU Electronic Technology; presents EUROWELD GROUP UAB as official BOCHU partner in Lithuania, Latvia and Estonia; scope includes BLT heads, FSCUT systems, software and service.",
            "confidence": "medium",
            "verification_status": "third_party_self_published_partner_claim_manufacturer_confirmation_and_scope_pending",
            "relationship_type": "bochu_parallel_baltic_partner_claim"
        },
        {
            "name": "KAMITEKA — BOCHU authorization claim requires territory and product-scope reconciliation",
            "entity_type": "partner_scope_verification_task",
            "role": "KAMITEKA's recent LinkedIn posts claim BOCHU authorization at company level and BOCHU wear-parts authorization for KAMITEKA CZ in Czechia and Slovakia. EUROWELD GROUP separately claims official BOCHU partnership across Lithuania, Latvia and Estonia. The two claims are not necessarily inconsistent: the product scopes and territories described differ, and the KAMITEKA global claim does not specify a precise geographic appointment in the post. Obtain confirmation from BOCHU identifying the contracting legal entity, countries, products (wear parts, heads, controls, software), exclusivity, effective dates and whether separate Baltic partners are appointed.",
            "url": "https://www.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA: authorized BOCHU representative; KAMITEKA CZ: authorized for wear-parts sales in Czech Republic and Slovakia. EUROWELD GROUP: official BOCHU partner claim in Lithuania, Latvia and Estonia dated 20 October 2026.",
            "confidence": "medium",
            "verification_status": "multiple_company_self_claims_scope_and_manufacturer_confirmation_pending",
            "relationship_type": "bochu_channel_scope_reconciliation"
        }
    ]
    sources = [{"name": x["name"], "ok": True, "url": x["url"], "results": [x]} for x in findings]
    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "KAMITEKA CZ s.r.o.", "BOCHU", "Shanghai BOCHU Electronic Technology Co., Ltd.", "EUROWELD GROUP UAB", "FSCUT", "BLT"],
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
        "selected_categories": ["partners", "market_channels", "manufacturer_verification", "territory_scope"],
        "summary": {
            "research_scope": "BOCHU manufacturer-side contact-page review and comparison of KAMITEKA and EUROWELD GROUP Baltic partner claims",
            "checked_at": "2026-12-30",
            "classification": "KAMITEKA and EUROWELD GROUP both publish BOCHU authorization/partnership claims. KAMITEKA specifies Czech/Slovak wear-parts authorization for KAMITEKA CZ and a broader BOCHU representative claim; EUROWELD GROUP specifies Lithuania, Latvia and Estonia and describes heads, controls, software and service. BOCHU's official contact page does not provide a complete distributor list and does not name KAMITEKA in its accessible office list. This is a scope-reconciliation lead, not evidence of contradiction or exclusivity.",
            "verification_tasks": [
                "Ask BOCHU to confirm the exact KAMITEKA legal entity/entities appointed, countries, product lines, authorization level, exclusivity and dates.",
                "Ask BOCHU whether EUROWELD GROUP's Baltic appointment is current and whether it is exclusive or product-specific.",
                "Compare the written KAMITEKA and EUROWELD appointment documents only if voluntarily published or supplied; do not infer conflict from overlapping geography alone."
            ]
        },
        "sources": sources,
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Reconcile BOCHU Baltic channel and product scope",
                "description": "Obtain manufacturer confirmation for KAMITEKA and EUROWELD GROUP, separately recording legal entity, country, product line, exclusivity and effective dates.",
                "priority": "high",
                "status": "pending"
            }
        ]
    }
    return save_research_report(report)
