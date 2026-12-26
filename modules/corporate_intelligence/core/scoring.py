"""Explainable evidence scoring; scores rank review priority, not truth."""
from __future__ import annotations

def score_finding(*, source_class: str = "unknown", has_primary_url: bool = False,
                  has_excerpt: bool = False, explicit_relationship: bool = False,
                  corroborating_sources: int = 0) -> tuple[float, list[str]]:
    weights = {"official_registry": 0.45, "official_company": 0.40,
               "official_buyer_notice": 0.38, "manufacturer_partner_page": 0.38,
               "reputable_media": 0.22, "aggregator": 0.12, "unknown": 0.05}
    score = weights.get(source_class, 0.05)
    reasons = [f"source_class:{source_class}"]
    if has_primary_url:
        score += 0.10
        reasons.append("primary_url_present")
    if has_excerpt:
        score += 0.05
        reasons.append("evidence_excerpt_present")
    if explicit_relationship:
        score += 0.15
        reasons.append("explicit_relationship_wording")
    if corroborating_sources:
        bonus = min(0.20, max(0, corroborating_sources) * 0.05)
        score += bonus
        reasons.append(f"independent_sources:{corroborating_sources}")
    return min(round(score, 3), 0.95), reasons
