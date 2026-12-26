"""Normalize TED/public procurement notices without inventing buyer-supplier links."""
from __future__ import annotations

def normalize_ted_notice(notice: dict) -> dict:
    if not isinstance(notice, dict):
        return {}
    fields = notice.get("BT-") if isinstance(notice.get("BT-"), dict) else {}
    return {
        "notice_id": notice.get("publication-number") or notice.get("ND"),
        "title": notice.get("title") or notice.get("TITLE"),
        "buyer": notice.get("buyer") or notice.get("contracting-authority"),
        "winner": notice.get("winner") or notice.get("awarded-supplier"),
        "procedure_type": notice.get("procedure-type"),
        "publication_date": notice.get("publication-date"),
        "source_url": notice.get("url") or notice.get("notice-url"),
        "raw": notice,
        "relationship_status": "candidate_only",
        "note": "Tender participation or award must be checked against the original notice and award decision."
    }
