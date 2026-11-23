"""Ищет номера телефонов в тексте."""
from __future__ import annotations
from modules.parser.patterns import PHONE_PATTERNS
from modules.parser.phone_from_match import phone_from_match

def extract_phones(text: str) -> list[str]:
    if not text:
        return []
        
    found: set[str] = set()
    
    # Ищем по всему тексту сразу, без искусственного деления на .split("\n")
    # Это позволяет находить номера, даже если регулярное выражение захватывает границы строк
    for pat in PHONE_PATTERNS:
        for m in pat.finditer(text):
            norm = phone_from_match(m)
            # Если функция нормализации вернула строку — добавляем её
            if norm:
                found.add(norm)
                
    return sorted(list(found))
