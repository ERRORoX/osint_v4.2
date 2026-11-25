"""Conservative contradiction detection for normalized investigation findings."""
import re
import unicodedata
from collections import defaultdict


def _norm(value):
    text = unicodedata.normalize("NFKC", str(value or "")).casefold().strip()
    return re.sub(r"\s+", " ", text)


def detect_finding_conflicts(findings):
    """Group different values asserted for the same entity attribute.

    A result is a review candidate, not proof that either source is wrong.
    Findings without a stable entity and attribute are deliberately ignored.
    """
    groups = defaultdict(list)
    for item in findings if isinstance(findings, list) else []:
        if not isinstance(item, dict):
            continue
        entity_type = _norm(item.get("entity_type"))
        entity_label = _norm(item.get("entity_label"))
        category = _norm(item.get("category"))
        metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        attribute = _norm(metadata.get("attribute") or item.get("title"))
        value = str(item.get("value") or "").strip()
        normalized_value = _norm(value)
        if not entity_type or not entity_label or not category or not attribute or not normalized_value:
            continue
        key = (entity_type, entity_label, category, attribute)
        groups[key].append(item)

    conflicts = []
    for (entity_type, entity_label, category, attribute), observations in groups.items():
        by_value = {}
        for item in observations:
            value = str(item.get("value") or "").strip()
            key = _norm(value)
            bucket = by_value.setdefault(key, {"value": value, "observations": []})
            bucket["observations"].append({
                "finding_id": item.get("id"),
                "module_id": item.get("module_id"),
                "source": item.get("source_name") or item.get("module_id") or "Не указан",
                "source_url": item.get("source_url") or "",
                "observed_at": item.get("observed_at") or "",
                "confidence": item.get("confidence"),
                "summary": item.get("summary") or "",
            })
        if len(by_value) < 2:
            continue
        values = list(by_value.values())
        conflicts.append({
            "entity_type": entity_type,
            "entity_label": next((str(x.get("entity_label")) for x in observations if x.get("entity_label")), entity_label),
            "category": category,
            "attribute": next((str(((x.get("metadata") if isinstance(x.get("metadata"), dict) else {}) or {}).get("attribute") or x.get("title")) for x in observations if x.get("title") or (isinstance(x.get("metadata"), dict) and x["metadata"].get("attribute"))), attribute),
            "values": values,
            "source_count": len({o["module_id"] for v in values for o in v["observations"] if o.get("module_id")}),
            "observation_count": sum(len(v["observations"]) for v in values),
            "status": "needs_review",
            "notice": "Источники сообщают разные значения. Это кандидат на проверку, а не подтверждённое противоречие.",
        })
    conflicts.sort(key=lambda x: (-x["source_count"], -x["observation_count"], x["entity_label"].casefold()))
    return conflicts
