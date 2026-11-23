"""Разбирает один блок текста на поля (телефон, дата, имя...)."""
from __future__ import annotations
from modules.parser.extract_phones import extract_phones
from modules.parser.extract_date import extract_date
from modules.parser.extract_time import extract_time
from modules.parser.extract_email import extract_email
from modules.parser.extract_name import extract_name
from modules.parser.detect_category import detect_category
from modules.parser.clean_text import clean_text

def parse_block(block: str) -> dict:
    phones = extract_phones(block)
    date = extract_date(block)
    time = extract_time(block)
    email = extract_email(block)
    name = extract_name(block)
    category = detect_category(block)
    text = clean_text(block, phones, date, time, email)
    return {
        "phones": phones,
        "name": name,
        "email": email,
        "date": date,
        "time": time,
        "text": text,
        "category": category,
        "raw": block.strip(),
    }
