"""Убирает из текста телефон, дату, время, email — оставляет смысл."""
from __future__ import annotations
import re
from modules.parser.patterns import PHONE_PATTERNS, DATE_PATTERNS, TIME_PATTERN

def clean_text(text: str, phones, date, time, email) -> str:
    result = text
    for pat in PHONE_PATTERNS:
        result = pat.sub("", result)
    if email:
        result = result.replace(email, "")
    for pat, _ in DATE_PATTERNS:
        result = pat.sub("", result)
    result = TIME_PATTERN.sub("", result)
    result = re.sub(
        r"(?:имя|name|контакт|contact|фио|ф\.?\s*и\.?\s*о\.?)[:\s]+[А-Яа-яA-Za-zЁё\s\-]{2,60}",
        "",
        result,
        flags=re.I,
    )
    result = re.sub(r"(?:сообщение|message|sms)[:\s]+", "", result, flags=re.I)
    result = re.sub(r"\s+", " ", result).strip(" ,;:-\n\t")
    return result if result else text.strip()
