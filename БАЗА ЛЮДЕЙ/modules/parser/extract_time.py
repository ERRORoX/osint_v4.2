"""Ищет время ЧЧ:ММ в тексте."""
from __future__ import annotations
from typing import Optional
from modules.parser.patterns import TIME_PATTERN

def extract_time(text: str) -> Optional[str]:
    m = TIME_PATTERN.search(text)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if 0 <= h <= 23 and 0 <= mi <= 59:
        return f"{h:02d}:{mi:02d}"
    return None
