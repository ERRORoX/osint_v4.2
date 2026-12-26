"""Map normalized findings into the existing graph_store payload contract."""
from __future__ import annotations
import hashlib
from urllib.parse import urlparse
from ..core.normalization import strip_legal_form

_ALLOWED = {"organization", "domain", "person", "location"}

def finding_to_graph(company_name: str, finding: dict) -> dict:
    label = str(finding.get("name") or finding.get("label") or "").strip()
    url = str(finding.get("url") or finding.get("source_url") or "").strip()
    if not label and not url:
        raise ValueError("A graph finding needs a label or source URL.")
    parsed = urlparse(url) if url else None
    if parsed and (parsed.scheme not in {"http", "https"} or not parsed.netloc):
        url, parsed = "", None
    kind = str(finding.get("entity_type") or "organization").lower()
    if kind not in _ALLOWED:
        kind = "organization"
    if not label:
        kind = "domain"
        label = parsed.netloc.lower()
    digest = hashlib.sha256((kind + "|" + label.casefold() + "|" + url.casefold()).encode()).hexdigest()[:24]
    node_id = "ci-modular-" + digest
    source = str(finding.get("source") or "Corporate Intelligence")
    excerpt = str(finding.get("excerpt") or "")[:900]
    confidence = finding.get("confidence", 0.25)
    try:
        confidence = max(0.0, min(float(confidence), 0.95))
    except (TypeError, ValueError):
        confidence = 0.25
    return {
        "nodes": [{
            "id": node_id, "type": kind, "label": label[:180],
            "details": ("Источник: " + source + (" | " + excerpt if excerpt else ""))[:1400],
            "provenance": {"source": source, "tool_id": "corporate-intelligence",
                           "source_url": url or None, "evidence": excerpt,
                           "observed_at": finding.get("observed_at"), "confidence": confidence}
        }],
        "edges": [{
            "source": "ci-research-company-" + hashlib.sha256(" ".join(strip_legal_form(company_name).split()).casefold().encode()).hexdigest()[:24],
            "target": node_id, "label": (str(finding.get("role") or "Упоминание") + " · кандидат")[:100],
            "directed": False,
            "provenance": {"source": source, "tool_id": "corporate-intelligence",
                           "source_url": url or None, "evidence": excerpt,
                           "observed_at": finding.get("observed_at"), "confidence": confidence}
        }]
    }
