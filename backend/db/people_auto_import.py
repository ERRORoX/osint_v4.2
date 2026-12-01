"""Local, conservative extraction of contact fields from user-provided documents."""
from __future__ import annotations

import re
import unicodedata

# Accept international and national phone formats, including spaces, brackets,
# dots and hyphens. Validation is performed on the digit count afterwards.
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s()./\-]{5,24}\d)(?!\w)")
EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")

# Labels are intentionally permissive: punctuation is optional and separators
# may be a colon, dash, tab or simply whitespace.
LABELS = {
    "name": re.compile(
        r"(?im)^\s*(?:ФИО|Ф\.?\s*И\.?\s*О\.?|полное\s+имя|фамилия\s+и\s+имя|"
        r"фамилия\s+имя\s+отчество|name|full\s+name)\s*[:：=\-–—]?\s*(.{3,180})$"
    ),
    "surname": re.compile(r"(?im)^\s*(?:фамилия|surname|last\s+name)\s*[:：=\-–—]?\s*(.{2,80})$"),
    "given_name": re.compile(r"(?im)^\s*(?:имя|first\s+name|given\s+name)\s*[:：=\-–—]?\s*(.{2,80})$"),
    "middle_name": re.compile(r"(?im)^\s*(?:отчество|middle\s+name)\s*[:：=\-–—]?\s*(.{2,80})$"),
    "phone": re.compile(r"(?im)^\s*(?:тел(?:ефон)?|мобильный|номер\s+телефона|контактный\s+телефон|phone|mobile|tel)\s*[:：=\-–—]?\s*(.{5,100})$"),
    "address": re.compile(r"(?im)^\s*(?:адрес|место\s+проживания|зарегистрирован(?:а)?\s+по\s+адресу|проживает|address|residence)\s*[:：=\-–—]?\s*(.{5,400})$"),
    "birth_date": re.compile(r"(?im)^\s*(?:дата\s+рождения|родился|родилась|birth\s+date|dob)\s*[:：=\-–—]?\s*(.{6,40})$"),
    "city": re.compile(r"(?im)^\s*(?:город|насел[её]нный\s+пункт|city)\s*[:：=\-–—]?\s*(.{2,100})$"),
    "country": re.compile(r"(?im)^\s*(?:страна|country)\s*[:：=\-–—]?\s*(.{2,100})$"),
}

_NAME_LINE = re.compile(
    r"^[А-ЯЁA-Z][А-ЯЁа-яёA-Za-z'’\-]{1,40}"
    r"(?:\s+[А-ЯЁA-Z][А-ЯЁа-яёA-Za-z'’\-]{1,40}){1,2}$"
)
_NAME_NOISE = {
    "паспортные данные", "персональные данные", "контактная информация",
    "результаты поиска", "информация о пользователе", "личные данные",
    "фамилия имя", "имя фамилия", "full name", "personal information",
    "contact information", "phone number", "telephone number",
}


def _clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip(" \t;,:|")


def _first(pattern, text):
    match = pattern.search(text or "")
    return _clean(match.group(1)) if match else ""


def _valid_phone(value):
    digits = re.sub(r"\D", "", value or "")
    # Exclude short IDs and implausibly long numeric strings.
    return _clean(value) if 7 <= len(digits) <= 15 else ""


def _phones_in_text(text):
    found = []
    seen = set()
    for match in PHONE_RE.finditer(text or ""):
        value = _valid_phone(match.group(0))
        digits = re.sub(r"\D", "", value)
        if value and digits not in seen:
            seen.add(digits)
            found.append((match.start(), value))
    return found


def _trim_name(value):
    value = _clean(value)
    # A PDF may place several fields on one visual line. Keep the name part.
    value = re.split(
        r"(?i)\s+(?:тел(?:ефон)?|мобильный|номер\s+телефона|phone|mobile|"
        r"адрес|address|email|e-mail|дата\s+рождения)\s*[:：=\-–—]?\s*",
        value, maxsplit=1,
    )[0]
    value = re.sub(r"[|;,\t]+$", "", value).strip()
    # Drop a phone/email accidentally appended without a field label.
    value = re.sub(r"\s+\+?\d[\d\s()./\-]{5,24}\d\s*$", "", value)
    value = re.sub(r"\s+[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\s*$", "", value, flags=re.I)
    return _clean(value)


def _name_candidates(lines):
    candidates = []
    for index, raw in enumerate(lines):
        line = _clean(raw)
        labelled = LABELS["name"].match(raw or "")
        if labelled:
            value = _trim_name(labelled.group(1))
            if value and value.lower() not in _NAME_NOISE:
                candidates.append((index, value, True))
            continue
        if line.lower() in _NAME_NOISE:
            continue
        # Handle PDF table rows where columns are separated by pipes,
        # tabs, repeated spaces or a comma before the phone.
        fragments = re.split(r"\s*\|\s*|\t+|\s{2,}|\s*,\s*(?=\+?\d)", line)
        for fragment in fragments:
            fragment = _trim_name(fragment)
            if _NAME_LINE.fullmatch(fragment) and fragment.lower() not in _NAME_NOISE:
                candidates.append((index, fragment, False))
                break
    # Combine separately labelled surname / first / middle name fields.
    if not any(explicit for _, _, explicit in candidates):
        parts = [_first(LABELS[key], "\n".join(lines))
                 for key in ("surname", "given_name", "middle_name")]
        joined = _clean(" ".join(part for part in parts if part))
        if len(joined.split()) >= 2:
            candidates.append((0, joined, True))
    # Deduplicate repeated extraction of the same name.
    result, seen = [], set()
    for item in candidates:
        key = re.sub(r"[^a-zа-яё]", "", item[1].lower())
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def extract_contact_candidates(text):
    """Extract multiple likely contacts from a text page without requiring labels.

    Explicit field labels are preferred. Unlabelled names are accepted only as
    standalone name-like lines and only when the page also contains a contact
    identifier (phone/email/address/date). Every result remains unverified.
    """
    text = unicodedata.normalize("NFKC", str(text or ""))[:1_800_000]
    lines = text.splitlines()
    names = _name_candidates(lines)
    phones = _phones_in_text(text)
    emails = [m.group(0) for m in EMAIL_RE.finditer(text)]
    email = emails[0] if emails else ""
    labelled_phone = _first(LABELS["phone"], text)
    if labelled_phone:
        labelled_valid = _valid_phone(labelled_phone)
        if labelled_valid:
            phones.insert(0, (0, labelled_valid))
    address = _first(LABELS["address"], text)
    if not address:
        for raw in lines:
            line = _clean(raw)
            if re.search(r"(?i)\b(?:ул\.?|улица|проспект|пр-т|дом|кв\.?|квартира|street|avenue|road|apt)\b", line) and len(line) >= 8:
                address = line[:400]
                break
    birth_date = _first(LABELS["birth_date"], text)
    city = _first(LABELS["city"], text)
    country = _first(LABELS["country"], text)

    if not (phones or email or address or birth_date):
        return []

    # For a single unlabelled name on a page, attach the available contact
    # fields. For multiple names, pair each name with the nearest phone line.
    results = []
    used_phones = set()
    for line_index, name, explicit in names:
        phone = ""
        if phones:
            if len(names) == 1:
                phone = phones[0][1]
                used_phones.add(re.sub(r"\D", "", phone))
            else:
                nearest = min(
                    phones,
                    key=lambda item: abs(
                        line_index - (text[:item[0]].count("\n") if item[0] else 0)
                    ),
                )
                phone = nearest[1]
                used_phones.add(re.sub(r"\D", "", phone))
        if not (phone or email or address or birth_date):
            continue
        results.append({
            "full_name": name[:180], "phone": phone, "email": email[:180],
            "address": address[:500], "birth_date": birth_date[:40],
            "city": city[:120], "country": country[:120],
            "notes": "Автоматически извлечено из предоставленного документа; проверьте точность.",
            "confidence": "unverified",
        })

    # Preserve useful contact details even if no reliable name line was found:
    # do not create a nameless person, but report no candidate to the caller.
    return results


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
        "birth_date": str(data.get("birth_date") or data.get("dob") or "")[:40],
        "city": str(data.get("city") or "")[:120],
        "country": str(data.get("country") or "")[:120],
        "region": str(data.get("region") or "")[:120],
        "citizenship": str(data.get("citizenship") or "")[:120],
        "notes": str(data.get("notes") or data.get("text") or "")[:4500],
        "confidence": "unverified",
    }
