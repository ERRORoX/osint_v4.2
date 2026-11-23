"""Определяет категорию записи: message / call / note / info."""
from __future__ import annotations
from modules.parser.patterns import CATEGORY_KEYWORDS

def detect_category(text: str) -> str:
    lower = text.lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return cat
    return "info"
