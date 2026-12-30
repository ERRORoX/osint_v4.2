"""Persist DAVI and Eurostamp channel evidence for the KAMITEKA corporate dossier."""
from .corporate_store import save_research_report
from .database import get_db

RUN_ID = "kamiteka_davi_eurostamp_channel_crosscheck_20261230-v1"


def load_kamiteka_davi_eurostamp_channel_crosscheck():
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM ci_research_runs WHERE id=?", (RUN_ID,)).fetchone()
    if exists:
        return {"run_id": RUN_ID, "status": "already_loaded", "findings_saved": 0}

    findings = [
        {
            "name": "DAVI-PROMAU S.r.l. — KAMITEKA-claimed trusted partner and supplier relationship",
            "entity_type": "company",
            "role": (
                "A KAMITEKA company-page post after EuroBLECH 2026 explicitly calls DAVI one of its "
                "trusted partners and says KAMITEKA supplies partner equipment and provides technical "
                "expertise, installation and long-term service. This supports a current company-claimed "
                "commercial/supply relationship. No public manufacturer-side confirmation of KAMITEKA "
                "as an authorized DAVI distributor for Lithuania or the wider Baltic region was found. "
                "No exclusivity or exact appointment territory is established."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claimed_commercial_partner_manufacturer_confirmation_pending",
            "relationship_type": "claimed_commercial_supplier_and_after_sales_partner",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA's EuroBLECH 2026 post names DAVI among its trusted partners and says it supplies partner equipment and provides technical expertise, installation and long-term service.",
        },
        {
            "name": "DAVI-PROMAU S.r.l. — manufacturer identity and official contact route",
            "entity_type": "company",
            "role": (
                "Independent exhibition and industry sources identify DAVI-PROMAU S.r.l. as an Italian "
                "manufacturer of plate rolling machines, angle rolls and customized rolling systems, "
                "and publish the manufacturer's direct contact details. The sources reviewed do not "
                "confirm KAMITEKA as a dealer or disclose a complete Baltic distributor list. This is "
                "the primary-source route for confirming KAMITEKA's channel status."
            ),
            "confidence": "high",
            "verification_status": "manufacturer_identity_independently_identified_dealer_appointment_unverified",
            "relationship_type": "manufacturer_and_confirmation_route",
            "url": "https://www.davi.com/",
            "excerpt": "DAVI-PROMAU Srl is identified as an Italian manufacturer of plate and angle rolling machines; manufacturer contact is published as davi-sales@davi.com.",
        },
        {
            "name": "Eurostamp Tooling — KAMITEKA-claimed trusted partner relationship; exact legal entity/scope to confirm",
            "entity_type": "company",
            "role": (
                "A KAMITEKA company-page post after EuroBLECH 2026 names Eurostamp among its trusted "
                "partners and says KAMITEKA supplies partner equipment and provides technical expertise, "
                "installation and long-term service. This supports a current company-claimed commercial "
                "relationship, but does not establish authorized distributor status or exclusivity. "
                "The Eurostamp brand is associated in public sources with Eurostamp Tooling S.r.l. "
                "in Italy and also with a Eurostamp GmbH-branded German website. The precise contracting "
                "manufacturer/entity behind KAMITEKA's relationship must be verified before merging "
                "these entities in the company graph."
            ),
            "confidence": "medium",
            "verification_status": "kamiteka_self_claimed_commercial_partner_entity_and_authorization_scope_unverified",
            "relationship_type": "claimed_commercial_supplier_and_after_sales_partner",
            "url": "https://lt.linkedin.com/company/kamiteka",
            "excerpt": "KAMITEKA's EuroBLECH 2026 post names Eurostamp among its trusted partners and says it supplies partner equipment and provides technical expertise, installation and long-term service.",
        },
        {
            "name": "Eurostamp Tooling S.r.l. — manufacturer/distributor directory and Baltic market lead",
            "entity_type": "company",
            "role": (
                "Eurostamp Tooling's own website describes its press-brake tooling range and links to "
                "a page titled Partners / authorized distributors, but the publicly accessible page "
                "renders the distributor list in an iframe that could not be extracted in this review. "
                "A third-party Waldec Group supplier page lists Eurostamp products as available in "
                "Estonia, Latvia and Lithuania, but does not name KAMITEKA and does not prove that "
                "Waldec or KAMITEKA is an authorized dealer. Treat Baltic availability as a market "
                "lead only, not a confirmed appointment."
            ),
            "confidence": "medium",
            "verification_status": "manufacturer_directory_exists_but_entries_unreadable_third_party_baltic_availability_lead",
            "relationship_type": "manufacturer_and_regional_market_availability_lead",
            "url": "https://eurostampsrl.it/partners",
            "excerpt": "Eurostamp's official site labels the page as its authorized distributor list; the page exposes an embedded list that was not readable. Waldec separately lists Eurostamp products as available in Estonia, Latvia and Lithuania.",
        },
        {
            "name": "Eurostamp Tooling / Eurostamp GmbH — separate public corporate identity references requiring resolution",
            "entity_type": "company",
            "role": (
                "The Italian Eurostamp Tooling S.r.l. site gives a manufacturing and warehouse address "
                "in Gragnano Trebbiense, Italy. A separate German Eurostamp GmbH-branded website gives "
                "a Frankfurt am Main registered address and markets press-brake tooling under the "
                "Eurostamp name. The public evidence reviewed is insufficient to determine the exact "
                "corporate relationship between these entities. Do not merge them as one legal company "
                "or infer KAMITEKA's contracting counterparty without confirmation."
            ),
            "confidence": "medium",
            "verification_status": "corporate_relationship_between_italian_and_german_entities_unverified",
            "relationship_type": "brand_and_legal_entity_resolution_task",
            "url": "https://www.eurostamp-abkantwerkzeuge.de/sonderanfragen/",
            "excerpt": "The German website identifies EUROSTAMP GMBH at Arndtstrasse 34-36, Frankfurt am Main; the Italian Eurostamp Tooling S.r.l. site identifies its production and offices in Gragnano Trebbiense, Italy.",
        }
    ]

    report = {
        "run_id": RUN_ID,
        "company": "MB KAMITEKA",
        "name_variants": ["MB KAMITEKA", "KAMITEKA", "DAVI", "DAVI-PROMAU S.r.l.", "Eurostamp", "Eurostamp Tooling S.r.l.", "Eurostamp GmbH"],
        "identity": {"legal_name": "MB KAMITEKA", "brand_name": "KAMITEKA", "jurisdiction": "LT"},
        "discovered_domain": "kamiteka.eu",
        "status": "completed",
        "scope": "partner_network",
        "selected_categories": ["manufacturer_relationships", "regional_distributor_verification", "legal_entity_resolution"],
        "summary": {
            "research_scope": "Cross-check KAMITEKA's DAVI and Eurostamp partner claims against manufacturer and third-party sources.",
            "checked_at": "2026-12-30",
            "key_result": "KAMITEKA publicly calls DAVI and Eurostamp trusted partners and describes supplying their equipment with installation and after-sales support. This supports company-claimed commercial relationships but does not independently confirm authorized distributor appointments or territorial rights. Eurostamp's manufacturer site has an authorized-distributor page, but the embedded list was not readable. A third-party supplier page lists Eurostamp products as available in the Baltic States without naming KAMITEKA.",
            "competitive_relevance": "DAVI and Eurostamp appear to be relevant supplier/brand relationships in KAMITEKA's metalworking equipment portfolio. Exact dealer status, territory, product scope and exclusivity remain unverified. Eurostamp corporate identity must be resolved before mapping the exact legal counterparty.",
            "davi_status": "KAMITEKA self-claims a trusted partner/supplier relationship; no manufacturer-side confirmation of KAMITEKA's authorized Baltic dealership was found in the reviewed public sources.",
            "eurostamp_status": "KAMITEKA self-claims a trusted partner/supplier relationship. Eurostamp publishes an authorized distributor directory, but its embedded entries were inaccessible. Waldec's Baltic availability listing does not identify KAMITEKA.",
            "verification_needed": "Ask DAVI-PROMAU to confirm whether MB KAMITEKA is an authorized distributor, reseller, integrator or service partner; specify countries, product lines, appointment dates and exclusivity. Ask Eurostamp to identify the exact contracting legal entity and confirm KAMITEKA's status, territories, product groups, validity and exclusivity. Obtain the actual Baltic dealer-directory entries.",
            "limitations": "KAMITEKA's LinkedIn post is self-published. Manufacturer-side dealer appointment confirmation has not been obtained. The Eurostamp distributor page uses an embedded list that was not extracted. Do not treat general product availability as proof of authorized dealership.",
            "deduplication_instruction": "DAVI and Eurostamp company claims and current public dealer-directory checks are recorded. Do not repeat basic searches unless a manufacturer response, readable dealer-list entry or new primary-source evidence appears."
        },
        "sources": [
            {"name": "KAMITEKA company LinkedIn — EuroBLECH 2026 partner statement", "ok": True, "url": "https://lt.linkedin.com/company/kamiteka", "results": [findings[0], findings[2]]},
            {"name": "DAVI-PROMAU manufacturer and industry profile", "ok": True, "url": "https://www.davi.com/", "results": [findings[1]]},
            {"name": "DAVI-PROMAU exhibition exhibitor profile", "ok": True, "url": "https://www.schweissen-schneiden.com/joining-cutting-surfacing/exhibitor-list/detail/davi-promau-srl-12f36", "results": [findings[1]]},
            {"name": "Eurostamp Tooling official about page", "ok": True, "url": "https://eurostampsrl.it/chi-siamo", "results": [findings[3]]},
            {"name": "Eurostamp Tooling official authorized distributor page", "ok": True, "url": "https://eurostampsrl.it/partners", "results": [findings[3]]},
            {"name": "Waldec Group Eurostamp supplier listing", "ok": True, "url": "https://waldecgroup.com/supplier/eurostamp/", "results": [findings[3]]},
            {"name": "Eurostamp GmbH official website contact / special inquiries page", "ok": True, "url": "https://www.eurostamp-abkantwerkzeuge.de/sonderanfragen/", "results": [findings[4]]}
        ],
        "findings": findings,
        "evidence": [],
        "manual_tasks": [
            {
                "title": "Confirm DAVI-PROMAU appointment and territory for KAMITEKA",
                "description": "Use DAVI's official sales contact to confirm whether MB KAMITEKA is an authorized distributor, reseller, integrator or service partner. Request the legal entity, Baltic countries covered, product scope, appointment dates, exclusivity and service obligations.",
                "priority": "high",
                "status": "open"
            },
            {
                "title": "Confirm Eurostamp contracting entity and KAMITEKA distributor status",
                "description": "Ask Eurostamp Tooling S.r.l. to identify the correct contracting manufacturer/legal entity and provide the current authorized distributor entries for Lithuania, Latvia and Estonia. Confirm KAMITEKA's channel role, territory, product scope, appointment dates and exclusivity. Resolve whether the German Eurostamp GmbH site is an affiliate, sales entity or separate company.",
                "priority": "high",
                "status": "open"
            }
        ]
    }
    return save_research_report(report)
