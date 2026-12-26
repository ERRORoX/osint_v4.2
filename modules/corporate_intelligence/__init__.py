"""Modular public-source corporate intelligence components.

This package is intentionally separate from the legacy modules package and
reuses the existing Flask routes, SQLite stores and shared OSINT graph.
"""
from .core.models import Finding, SourceRecord
from .core.normalization import normalize_company_name, company_name_variants
from .core.scoring import score_finding

__all__ = ["Finding", "SourceRecord", "normalize_company_name", "company_name_variants", "score_finding"]
