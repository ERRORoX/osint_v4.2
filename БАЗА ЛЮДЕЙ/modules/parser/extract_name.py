"""Ищет имя / ФИО в тексте."""
from __future__ import annotations
from typing import Optional
from modules.parser.patterns import NAME_PATTERNS

def extract_name(text: str) -> Optional[str]:
    for pat in NAME_PATTERNS:
        m = pat.search(text)
        if m:
            return m.group(1).strip()
    return None
