"""Парсер VCF (vCard) файлов."""
from __future__ import annotations

from io import StringIO
import vobject


def parse_vcf(vcf_content: str) -> list[dict]:
    """Читает все vCard-компоненты из одного VCF-файла."""
    contacts = []
    for component in vobject.readComponents(StringIO(vcf_content)):
        if getattr(component, "name", "").upper() == "VCARD":
            contacts.append(_parse_vcard(component))
    return contacts


def _values(component, key: str) -> list[str]:
    value = getattr(component, key, None)
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [str(item.value).strip() for item in items if getattr(item, "value", None)]


def _parse_vcard(vcard) -> dict:
    phones = _values(vcard, "tel")
    emails = _values(vcard, "email")
    names = _values(vcard, "fn")
    notes = _values(vcard, "note")
    orgs = _values(vcard, "org")
    titles = _values(vcard, "title")
    birthdays = _values(vcard, "bday")
    return {
        "name": names[0] if names else None,
        "phone": phones[0] if phones else None,
        "phones": phones,
        "email": emails[0] if emails else None,
        "emails": emails,
        "notes": notes[0] if notes else None,
        "organization": orgs[0] if orgs else None,
        "title": titles[0] if titles else None,
        "birthday": birthdays[0] if birthdays else None,
    }
