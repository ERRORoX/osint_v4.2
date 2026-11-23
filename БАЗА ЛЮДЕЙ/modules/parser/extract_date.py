"""Ищет дату в тексте (ДД.ММ.ГГГГ или ГГГГ-ММ-ДД)."""
from __future__ import annotations
from typing import Optional
from modules.parser.patterns import DATE_PATTERNS

def extract_date(text: str) -> Optional[str]:
    for pat, fmt in DATE_PATTERNS:
        m = pat.search(text)
        if not m:
            continue
        if fmt == "dmy":
            d, mo, y = m.groups()
            y = y if len(y) == 4 else ("20" + y if int(y) < 50 else "19" + y)
            return f"{y}-{int(mo):02d}-{int(d):02d}"
        y, mo, d = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None
