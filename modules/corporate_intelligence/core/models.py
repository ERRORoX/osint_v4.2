"""Stable, provider-neutral data contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(slots=True)
class SourceRecord:
    source_id: str
    source_name: str
    status: str = "success"
    query: str = ""
    fetched_at: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(slots=True)
class Finding:
    label: str
    entity_type: str = "organization"
    role: str = "mention"
    source_id: str = ""
    source_name: str = ""
    source_url: str | None = None
    excerpt: str = ""
    observed_at: str | None = None
    confidence: float = 0.0
    confidence_reasons: list[str] = field(default_factory=list)
    attributes: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.label, "entity_type": self.entity_type, "role": self.role,
            "source": self.source_name, "source_id": self.source_id,
            "url": self.source_url, "excerpt": self.excerpt,
            "observed_at": self.observed_at, "confidence": round(self.confidence, 3),
            "confidence_reasons": list(self.confidence_reasons),
            "attributes": dict(self.attributes),
        }
