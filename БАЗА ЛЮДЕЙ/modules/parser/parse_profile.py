"""Разбор анкеты/OSINT-текста: телефон, ФИО, страна, VK, OK, Telegram..."""
from __future__ import annotations

import re
from typing import Optional

from modules.db.calculate_age import calculate_age
from modules.db.normalize_phone import normalize_phone
from modules.parser.patterns import DATE_PATTERNS
from modules.parser.extract_phones import extract_phones  # Используем единый инструмент

# Строка-метка: эмодзи/├/└ можно пропускать, затем «Телефон: значение»
LABEL_LINE = re.compile(
    r"^[^\nА-Яа-яA-Za-zЁё]*"
    r"(?P<label>[А-Яа-яA-Za-zЁё][А-Яа-яA-Za-zЁё\s/.\-]{0,40}?)"
    r"[ \t]*:[ \t]*"
    r"(?P<value>.+)\s*$",
    re.M,
)

URL_RE = re.compile(r"https?://[^\s\)\]]+")

LABEL_MAP = {
    "телефон": "phone", "phone": "phone", "номер": "phone",
    "operator": "operator", "оператор": "operator",
    "регион": "region", "region": "region",
    "страна": "country", "country": "country",
    "фио": "name", "имя": "name", "name": "name", "ф.и.о": "name",
    "дата рождения": "birth_date", "день рождения": "birth_date", "др": "birth_date", "birth": "birth_date",
    "возраст": "age", "age": "age",
    "телефонные книги": "phonebook", "телефонная книга": "phonebook", "phonebook": "phonebook",
    "вконтакте": "vk", "vk": "vk", "одноклассники": "ok", "ok": "ok",
    "telegram": "telegram", "телеграм": "telegram", "tg": "telegram",
    "email": "email", "почта": "email", "instagram": "instagram", "инстаграм": "instagram",
    "whatsapp": "whatsapp", "ватсап": "whatsapp", "город": "city", "city": "city",
    "адрес": "address", "address": "address", "facebook": "facebook", "фейсбук": "facebook",
    "tiktok": "tiktok", "тикток": "tiktok",
    "max": "max",
    "мобильный банк": "bank", "bank": "bank",
}

def _norm_label(label: str) -> str:
    key = re.sub(r"\s+", " ", label.strip().lower())
    key = key.replace("ё", "е")
    key = re.sub(r"^[^\wа-яa-z]+", "", key, flags=re.I)
    return LABEL_MAP.get(key, key)

def _parse_date(value: str) -> Optional[str]:
    for pat, fmt in DATE_PATTERNS:
        m = pat.search(value)
        if not m:
            continue
        if fmt == "dmy":
            d, mo, y = m.groups()
            y = y if len(y) == 4 else ("20" + y if int(y) < 50 else "19" + y)
            return f"{y}-{int(mo):02d}-{int(d):02d}"
        y, mo, d = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", value)
    if m:
        return m.group(0)
    return None

def _parse_social(platform: str, value: str) -> dict:
    urls = URL_RE.findall(value)
    url = urls[0] if urls else ""
    title = value
    if url:
        title = value.replace(url, "").strip(" ()[],;")
    title = re.sub(r"\s+", " ", title).strip(" ()[],;")
    
    extra = ""
    if platform == "telegram":
        ids = re.findall(r"\d{5,}", value)
        extra = ", ".join(ids)
        if not title or title == value:
            title = extra or value
    return {
        "platform": platform,
        "title": title.strip() or platform,
        "url": url,
        "extra": extra,
        "raw": value.strip(),
    }

def parse_profile(text: str) -> dict:
    profile = {
        "phone": None, "phones": [], "name": None, "operator": None,
        "country": None, "region": None, "birth_date": None, "age": None, "email": None,
        "city": None, "address": None, "phonebook_aliases": [], "social": [],
        "max": None, "bank": None,
        "raw": text.strip(), "fields_found": [],
    }

    for m in LABEL_LINE.finditer(text):
        kind = _norm_label(m.group("label"))
        value = m.group("value").strip()
        if not value:
            continue
        profile["fields_found"].append(kind)

        if kind == "phone":
            # Используем глобальный стабильный экстрактор вместо локальной регулярки
            phones = extract_phones(value)
            if phones:
                profile["phone"] = phones[0]
                for p in phones:
                    if p not in profile["phones"]:
                        profile["phones"].append(p)
        elif kind == "name":
            profile["name"] = value
        elif kind == "operator":
            profile["operator"] = value
        elif kind == "country":
            profile["country"] = value
        elif kind == "region":
            profile["region"] = value
        elif kind == "birth_date":
            parsed_date = _parse_date(value) or value
            profile["birth_date"] = parsed_date
            if parsed_date:
                profile["age"] = calculate_age(parsed_date)
        elif kind == "age":
            digits = re.search(r"\d{1,3}", value)
            profile["age"] = int(digits.group(0)) if digits else None
        elif kind == "email":
            profile["email"] = value
        elif kind == "city":
            profile["city"] = value
        elif kind == "address":
            profile["address"] = value
        elif kind == "phonebook":
            parts = [p.strip() for p in re.split(r"[,;|/]", value) if p.strip()]
            for part in parts:
                only_digits = normalize_phone(part)
                # Безопасно проверяем, является ли элемент телефонным номером
                if only_digits and len(only_digits) >= 10 and extract_phones(part):
                    if only_digits not in profile["phones"]:
                        profile["phones"].append(only_digits)
                    if not profile["phone"]:
                        profile["phone"] = only_digits
                else:
                    profile["phonebook_aliases"].append(part)
        elif kind in ("vk", "ok", "telegram", "instagram", "whatsapp", "facebook", "tiktok"):
            profile["social"].append(_parse_social(kind, value))
        elif kind == "max":
            urls = URL_RE.findall(value)
            if urls:
                profile["max"] = urls[0]
        elif kind == "bank":
            profile["bank"] = value

    if not profile["phone"]:
        all_phones = extract_phones(text)
        if all_phones:
            profile["phone"] = all_phones[0]
            profile["phones"] = all_phones

    return profile

def is_structured_profile(text: str) -> bool:
    labels = {_norm_label(m.group("label")) for m in LABEL_LINE.finditer(text)}
    markers = {"phone", "name", "operator", "country", "vk", "ok", "telegram", "phonebook", "birth_date"}
    return len(labels & markers) >= 2
