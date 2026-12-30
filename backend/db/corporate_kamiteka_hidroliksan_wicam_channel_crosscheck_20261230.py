"""Persist Hidroliksan and WiCAM channel evidence for the KAMITEKA corporate dossier."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_hidroliksan_wicam_channel_crosscheck_20261230-v1"


def load_kamiteka_hidroliksan_wicam_channel_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "Hidroliksan Halim Usta — KAMITEKA-claimed trusted partner and equipment supplier relationship",
            "entity_type": "company",
            "role": (
                "A KAMITEKA company-page post after EuroBLECH 2026 names Hidroliksan among its trusted "
                "partners and says KAMITEKA supplies partner equipment and provides technical expertise, "
                "installation and long-term service. This supports a current company-claimed commercial "
                "relationship, but no manufacturer-side confirmation of KAMITEKA as an authorized dealer "
                "for Lithuania or the Baltic States was found. Hidroliksan says it exports through dealers "
                "to more than 40 countries; this general statement does not identify KAMITEKA or its territory."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claimed_commercial_partner_manufacturer_confirmation_pending",
            "relationship_type": "claimed_commercial_supplier_and_after_sales_partner",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA's EuroBLECH 2026 post names Hidroliksan among its trusted partners and says it supplies partner equipment and provides technical expertise, installation and long-term service.",
        },
        {
            "name": "Hidroliksan Halim Usta — manufacturer identity, export model and official contact route",
            "entity_type": "company",
            "role": (
                "Hidroliksan's official corporate page describes the Turkish manufacturer of hydraulic "
                "presses and states that it exports to more than 40 countries through distributors. "
                "The public page reviewed does not name KAMITEKA or provide a readable complete list of "
                "country distributors. This establishes the manufacturer's distributor-based export "
                "model, not KAMITEKA's appointment."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_export_model_confirmed_specific_kamiteka_appointment_unverified",
            "relationship_type": "manufacturer_and_confirmation_route",
            "url": "https://www.hidroliksan.com/en/corporate-29/about_us-218.html",
            "excerpt": "Hidroliksan states that it exports products to more than 40 countries through its distributors.",
        },
        {
            "name": "WiCAM GmbH — KAMITEKA-claimed trusted partner / software supply relationship",
            "entity_type": "company",
            "role": (
                "A KAMITEKA company-page post after EuroBLECH 2026 names WiCAM among its trusted "
                "partners and says KAMITEKA supplies partner equipment and provides technical expertise, "
                "installation and long-term service. Because WiCAM is a CAD/CAM and nesting software "
                "provider, the exact relationship may be software resale, implementation, integration "
                "or service rather than machinery distribution. No manufacturer-side confirmation of "
                "KAMITEKA as an authorized WiCAM reseller or implementation partner was found."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claimed_partner_role_and_territory_unverified",
            "relationship_type": "claimed_software_commercial_and_technical_partner",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA's EuroBLECH 2026 post names WiCAM among its trusted partners and says it supplies partner solutions with technical expertise, installation and long-term service.",
        },
        {
            "name": "WiCAM GmbH — official worldwide branch and reseller directory",
            "entity_type": "company",
            "role": (
                "WiCAM's official worldwide page lists branches and dealers in the Netherlands, France, "
                "Poland, India, USA/Canada, Japan, China and Ireland. The page reviewed does not list "
                "Lithuania, Latvia or Estonia, nor KAMITEKA. WiCAM Benelux is an official WiCAM subsidiary "
                "serving the Netherlands and Belgium; WiCAM Poland is its Polish branch. The published "
                "locations page is not necessarily a complete list of every independent reseller or "
                "integration partner, so omission does not prove that KAMITEKA has no relationship."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_locations_reviewed_kamiteka_not_named_in_published_locations",
            "relationship_type": "manufacturer_and_published_channel_directory",
            "url": "https://wicam.com/en/locations/",
            "excerpt": "WiCAM lists branches and dealers in the Netherlands, France, Poland, India, USA/Canada, Japan, China and Ireland; Lithuania, Latvia, Estonia and KAMITEKA are not named on this page.",
        },
        {
            "name": "WiCAM Benelux B.V. — manufacturer-owned regional channel for Netherlands and Belgium",
            "entity_type": "company",
            "role": (
                "WiCAM states that it acquired the CAD/CAM division of ISD Benelux in 2015 and founded "
                "WiCAM Benelux B.V., which offers the complete WiCAM product range, service, consulting "
                "and software development for customers in the Netherlands and Belgium. This is a "
                "manufacturer-confirmed regional branch, not evidence of any relationship with KAMITEKA."
            ),
            "confidence": "high",
            "verification_status": "official_manufacturer_branch_and_territory_confirmed",
            "relationship_type": "manufacturer_owned_regional_branch",
            "url": "https://wicam.com/en/locations/wicam-benelux/",
            "excerpt": "WiCAM says it founded WiCAM Benelux B.V. in 2015 and that the entity provides the full WiCAM range and services in the Netherlands and Belgium.",
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "Hidroliksan", "Hidroliksan Halim Usta", "WiCAM", "WiCAM GmbH"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["manufacturer_relationships", "regional_distributor_verification", "software_channel_mapping"],
        "summary": {
            "research_scope": "Cross-check KAMITEKA's Hidroliksan and WiCAM partner claims against official manufacturer information and regional channel pages.",
            "checked_at": "2026-12-30",
            "key_result": "KAMITEKA's EuroBLECH 2026 post names Hidroliksan and WiCAM among its trusted partners and claims equipment/solution supply with installation and after-sales support. Hidroliksan confirms it exports through distributors to more than 40 countries but does not name KAMITEKA. WiCAM's official locations page lists branches/dealers in several countries but does not name KAMITEKA or the Baltic States. WiCAM Benelux is a manufacturer-established regional branch for the Netherlands and Belgium.",
            "competitive_relevance": "Both brands appear in KAMITEKA's claimed partner portfolio. Hidroliksan may represent a hydraulic-press supplier relationship. WiCAM may represent software resale, implementation or integration; the role must not be assumed to be machinery distribution. The WiCAM Benelux and Poland channels are relevant regional reference points but no conflict with KAMITEKA is established.",
            "hidroliksan_status": "KAMITEKA self-claims a trusted partner relationship; Hidroliksan's distributor-based export model is confirmed, but KAMITEKA's appointment and Baltic territory are unverified.",
            "wicam_status": "KAMITEKA self-claims a trusted partner relationship. WiCAM's public locations page does not list KAMITEKA or Baltic offices/dealers. A software reseller, integration or service role remains possible but unconfirmed.",
            "verification_needed": "Ask Hidroliksan whether MB KAMITEKA is an authorized distributor, reseller or service partner, and confirm Baltic countries, product scope, dates and exclusivity. Ask WiCAM whether KAMITEKA is a reseller, implementation/integration partner, service partner or customer; confirm countries, software modules, appointment validity and any relationship with WiCAM Benelux or WiCAM Poland.",
            "limitations": "KAMITEKA's post is self-published. Manufacturer-side confirmation was not found. WiCAM's locations page lists published branches/dealers but may not enumerate every independent integration or reseller arrangement. Hidroliksan's general export count does not establish a specific Baltic appointment.",
            "deduplication_instruction": "Hidroliksan and WiCAM claims and official public channel pages are recorded. Do not repeat basic searches unless a manufacturer response or new primary-source evidence appears."
        },
        "sources": [
            {"name": "KAMITEKA company LinkedIn — EuroBLECH 2026 partner statement", "ok": True, "url": "https://lt.linkedin.com/company/kamiteka", "results": [findings[0], findings[2]]},
            {"name": "Hidroliksan official corporate/about page", "ok": True, "url": "https://www.hidroliksan.com/en/corporate-29/about_us-218.html", "results": [findings[1]]},
            {"name": "Hidroliksan official website", "ok": True, "url": "https://www.hidroliksan.com/", "results": [findings[1]]},
            {"name": "WiCAM official worldwide offices and resellers", "ok": True, "url": "https://wicam.com/en/locations/", "results": [findings[3]]},
            {"name": "WiCAM Benelux official branch page", "ok": True, "url": "https://wicam.com/en/locations/wicam-benelux/", "results": [findings[4]]},
            {"name": "WiCAM official contact page", "ok": True, "url": "https://wicam.com/en/contact/", "results": [findings[3]]}
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm Hidroliksan distributor appointment for KAMITEKA",
                "description": "Use Hidroliksan's official contact route to confirm whether MB KAMITEKA is an authorized distributor, reseller or service partner. Request legal entity, Baltic countries, hydraulic press product groups, appointment dates, exclusivity and service obligations.",
                "priority": "high",
                "status": "open"
            },
            {
                "title": "Confirm WiCAM's exact relationship with KAMITEKA",
                "description": "Ask WiCAM whether KAMITEKA is a software reseller, implementation/integration partner, service partner or customer. Confirm countries, PN product modules, appointment validity, territory, exclusivity and whether the relationship is coordinated with WiCAM Benelux or WiCAM Poland.",
                "priority": "high",
                "status": "open"
            }
        ]
    }
    return save_research_report(report)
