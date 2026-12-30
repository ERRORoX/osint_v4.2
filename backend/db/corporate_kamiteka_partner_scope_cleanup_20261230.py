"""Keep the KAMITEKA corporate dossier limited to the client-requested partner-network task.

This cleanup is deliberately scoped to the MB KAMITEKA dossier only. It never
touches other companies, shared OSINT tables, graph data, or user attachments.
"""
import json
from .database import get_db

KEEP_RUN_IDS = {
    "kamiteka-partners-20261227",
    "kamiteka-partners-supplement-20261227",
    "kamiteka-public-contact-identifiers-20261228",
    "kamiteka-company-profile-registry-20261228",
    "kamiteka-partner-verification-20261228-v2",
    "kamiteka-partner-network-supplement-20261228",
    "kamiteka-manufacturer-side-confirmation-20261228-v1",
    "kamiteka-volter-address-registry-refresh-20261230-v1",
    "kamiteka-lemans-manufacturer-contacts-commercial-footprint-20261230-v1",
    "kamiteka-volter-corporate-link-refresh-20261230-v1",
    "kamiteka-tigemma-thunderlaser-refresh-20261230-v1",
    "kamiteka_five_brand_partner_primary_source_crosscheck_20261230-v1",
    "kamiteka_five_brand_secondary_followup_20261230-v1",
    "kamiteka_five_brand_market_channel_refresh_20261230-v1",
    "kamiteka_client_partner_assignment_refresh_20261230-v1",
    "kamiteka_brand_project_claims_refresh_20261230-v1",
    "kamiteka_individual_installation_detail_review_20261230-v1",
    "kamiteka_bochu_baltic_channel_crosscheck_20261230-v1",
    "kamiteka_bochu_channel_market_context_20261230-v1",
    "kamiteka_bochu_official_channel_check_20261230-v1",
    "kamiteka_sherlock_bochu_domain_queries_20261230-v1",
    "kamiteka_sherlock_ozgenc_domain_query_20261230-v1",
    "kamiteka_sherlock_tigemma_domain_query_20261230-v1",
    "kamiteka_sherlock_transfluid_domain_query_20261230-v1",
    "kamiteka_transfluid_official_sales_network_crosscheck_20261230-v1",
    "kamiteka_transfluid_manufacturer_confirmation_route_20261230-v1",
    "kamiteka_nanxing_channel_crosscheck_20261230-v1",
    "kamiteka_bochu_channel_status_refresh_20261230-v1",
    "kamiteka_davi_eurostamp_channel_crosscheck_20261230-v1",
    "kamiteka_hidroliksan_wicam_channel_crosscheck_20261230-v1",
    "kamiteka_sherlock_email_info_query_20261230-v1",
    "kamiteka_brand_scope_followup_20261230-v1",
    "kamiteka_partner_network_completion_20261230-v1",
    "kamiteka_partner_network_completion_20261230-v2",
    "kamiteka_partner_network_completion_20261230-v3",
    "kamiteka_partner_network_completion_20261230-v4",
    "kamiteka_partner_network_completion_20261230-v5",
    "kamiteka_manufacturer_directory_brand_relationship_refresh_20261230-v1",
    "kamiteka_homepage_partner_claims_20261230-v1",
    "kamiteka_independent_channel_expansion_20261230-v1",
    "kamiteka_independent_media_and_channel_followup_20261230-v1",
    "kamiteka-ip-domain-lemans-infrastructure-20261230-v1",
    "kamiteka_product_bom_service_claims_20261230-v1",
}


def cleanup_kamiteka_partner_scope():
    """Remove only off-scope KAMITEKA runs and orphaned findings from the shared CI store."""
    with get_db() as conn:
        company_rows = conn.execute(
            """SELECT id, canonical_name, brand_name, website
               FROM ci_companies
               WHERE upper(trim(COALESCE(brand_name, ''))) = 'KAMITEKA'
                 AND (
                    lower(COALESCE(website, '')) LIKE '%kamiteka.eu%'
                    OR upper(trim(COALESCE(canonical_name, ''))) = 'MB KAMITEKA'
                 )"""
        ).fetchall()

        if not company_rows:
            return {"status": "no_target_company", "runs_deleted": 0, "findings_deleted": 0}

        totals = {"status": "completed", "companies_processed": 0,
                  "runs_kept": 0, "runs_deleted": 0, "findings_deleted": 0}
        for company in company_rows:
            company_id = company["id"]
            runs = conn.execute(
                "SELECT id, report_json FROM ci_research_runs WHERE company_id=?",
                (company_id,),
            ).fetchall()
            keep = set()
            for run in runs:
                run_id = str(run["id"])
                try:
                    report = json.loads(run["report_json"] or "{}")
                except (TypeError, ValueError):
                    report = {}
                if run_id in KEEP_RUN_IDS:
                    keep.add(run_id)

            # Fail closed: never purge a dossier if the curated partner seed is absent.
            if not keep:
                totals["status"] = "skipped_missing_partner_runs"
                continue

            delete_ids = [str(run["id"]) for run in runs if str(run["id"]) not in keep]
            for run_id in delete_ids:
                conn.execute("DELETE FROM ci_research_runs WHERE id=? AND company_id=?",
                             (run_id, company_id))

            orphan_count = conn.execute(
                """SELECT COUNT(*) AS n FROM ci_findings f
                   WHERE f.company_id=?
                     AND NOT EXISTS (
                       SELECT 1 FROM ci_evidence e
                       JOIN ci_research_runs r ON r.id=e.run_id
                       WHERE e.finding_id=f.id AND r.company_id=f.company_id
                     )""",
                (company_id,),
            ).fetchone()["n"]
            conn.execute(
                """DELETE FROM ci_findings
                   WHERE company_id=?
                     AND NOT EXISTS (
                       SELECT 1 FROM ci_evidence e
                       JOIN ci_research_runs r ON r.id=e.run_id
                       WHERE e.finding_id=ci_findings.id
                         AND r.company_id=ci_findings.company_id
                     )""",
                (company_id,),
            )
            totals["companies_processed"] += 1
            totals["runs_kept"] += len(keep)
            totals["runs_deleted"] += len(delete_ids)
            totals["findings_deleted"] += int(orphan_count or 0)

        return totals
