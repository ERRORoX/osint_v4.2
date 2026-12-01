"""Conservative, local-only extraction of contact fields from user-provided documents."""
from __future__ import annotations

import re
import unicodedata

PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s()./-]{5,22}\d)(?!\w)")
EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
LABELS = {
    "name": re.compile(r"(?im)^\s*(?:Ф\.?И\.?О\.?|фио|полное имя|фамилия и имя|name|full name)\s*[:：—-]\s*(.{3,180})$"),
    "surname": re.compile(r"(?im)^\s*(?:фамилия|surname|last name)\s*[:：—-]\s*(.{2,80})$"),
    "given_name": re.compile(r"(?im)^\s*(?:имя|first name|given name)\s*[:：—-]\s*(.{2,80})$"),
    "middle_name": re.compile(r"(?im)^\s*(?:отчество|middle name)\s*[:：—-]\s*(.{2,80})$"),
    "phone": re.compile(r"(?im)^\s*(?:телефон|мобильный|номер телефона|phone|mobile|контактный телефон)\s*[:：—-]\s*(.{5,80})$"),
    "address": re.compile(r"(?im)^\s*(?:адрес|место проживания|зарегистрирован по адресу|address|residence)\s*[:：—-]\s*(.{5,400})$"),
    "birth_date": re.compile(r"(?im)^\s*(?:дата рождения|родился|родилась|birth date|dob)\s*[:：—-]\s*(.{6,40})$"),
    "city": re.compile(r"(?im)^\s*(?:город|населённый пункт|населенный пункт|city)\s*[:：—-]\s*(.{2,100})$"),
    "country": re.compile(r"(?im)^\s*(?:страна|country)\s*[:：—-]\s*(.{2,100})$"),
}


def _first(pattern, text):
    match = pattern.search(text or "")
    return re.sub(r"\s+", " ", match.group(1)).strip(" ;,") if match else ""


def _valid_phone(value):
    digits = re.sub(r"\D", "", value or "")
    return value.strip() if 7 <= len(digits) <= 15 else ""


def extract_contact_candidates(text):
    """Extract only explicitly labelled names; avoid guessing names from arbitrary prose."""
    text = unicodedata.normalize("NFKC", str(text or ""))[:1_800_000]
    name = _first(LABELS["name"], text)
    if not name:
        parts = [_first(LABELS[key], text) for key in ("surname", "given_name", "middle_name")]
        name = " ".join(part for part in parts if part)
    if len(name) < 2:
        return []
    phone = _valid_phone(_first(LABELS["phone"], text))
    if not phone:
        phone_match = next((m.group(0) for m in PHONE_RE.finditer(text) if _valid_phone(m.group(0))), "")
        phone = _valid_phone(phone_match)
    email_match = EMAIL_RE.search(text)
    email = email_match.group(0) if email_match else ""
    address = _first(LABELS["address"], text)
    birth_date = _first(LABELS["birth_date"], text)
    city = _first(LABELS["city"], text)
    country = _first(LABELS["country"], text)
    if not (phone or email or address or birth_date):
        return []
    return [{
        "full_name": name[:180], "phone": phone, "email": email[:180],
        "address": address[:500], "birth_date": birth_date[:20],
        "city": city[:120], "country": country[:120],
        "notes": "Автоматически извлечено из предоставленного документа; проверьте точность.",
        "confidence": "unverified",
    }]


def extract_structured_contact(data):
    if not isinstance(data, dict):
        return None
    name = str(data.get("full_name") or data.get("fio") or data.get("person_name") or data.get("name") or "").strip()
    phone = str(data.get("phone") or data.get("mobile") or data.get("telephone") or "").strip()
    email = str(data.get("email") or "").strip()
    identifiers = data.get("identifiers") if isinstance(data.get("identifiers"), list) else []
    if not phone:
        phone = next((str(x.get("value") or "").strip() for x in identifiers
                      if isinstance(x, dict) and str(x.get("kind") or "").lower() == "phone"), "")
    if not email:
        email = next((str(x.get("value") or "").strip() for x in identifiers
                      if isinstance(x, dict) and str(x.get("kind") or "").lower() == "email"), "")
    if len(name) < 2 or not (phone or email or str(data.get("address") or "").strip() or str(data.get("birth_date") or data.get("dob") or "").strip()):
        return None
    return {
        "full_name": name[:180], "phone": phone[:80], "email": email[:180],
        "address": str(data.get("address") or "")[:500],
        "birth_date": str(data.get("birth_date") or data.get("dob") or "")[:20],
        "city": str(data.get("city") or "")[:120],
        "country": str(data.get("country") or "")[:120],
        "region": str(data.get("region") or "")[:120],
        "citizenship": str(data.get("citizenship") or "")[:120],
        "notes": str(data.get("notes") or data.get("text") or "")[:4500],
        "confidence": "unverified",
    }
