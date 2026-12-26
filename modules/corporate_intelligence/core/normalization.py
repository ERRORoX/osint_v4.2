"""Company-name normalization; deliberately conservative about legal identity."""
from __future__ import annotations
import re
from urllib.parse import urlparse

_LEGAL_PREFIXES = ("MB", "UAB", "AB", "AS", "SIA", "OÜ", "OU", "SA", "BV", "NV", "GMBH", "LTD", "LIMITED", "INC", "LLC", "PLC")
_LEGAL_SUFFIXES = ("MB", "UAB", "AB", "AS", "SIA", "OÜ", "OU", "GMBH", "LTD", "LIMITED", "INC", "LLC", "PLC")

def normalize_company_name(value: str) -> str:
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    return value.casefold()

def strip_legal_form(value: str) -> str:
    parts = re.sub(r"\s+", " ", str(value or "")).strip().split()
    if parts and parts[0].rstrip(".").upper() in _LEGAL_PREFIXES:
        parts = parts[1:]
    if parts and parts[-1].rstrip(".,").upper() in _LEGAL_SUFFIXES:
        parts = parts[:-1]
    return " ".join(parts).strip()

def company_name_variants(value: str) -> list[str]:
    original = re.sub(r"\s+", " ", str(value or "")).strip()
    stripped = strip_legal_form(original)
    values = []
    for item in (original, stripped):
        if item and normalize_company_name(item) not in {normalize_company_name(x) for x in values}:
            values.append(item)
    return values

def normalize_domain(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else "https://" + raw)
    host = (parsed.hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host
