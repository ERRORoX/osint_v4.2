"""Ищет email в тексте."""
from __future__ import annotations
from typing import Optional
from modules.parser.patterns import EMAIL_PATTERN

def extract_email(text: str) -> Optional[str]:
    m = EMAIL_PATTERN.search(text)
    return m.group(0) if m else None
