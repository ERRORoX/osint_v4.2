"""Парсер VCF (vCard) файлов."""
from __future__ import annotations

import vobject
from io import StringIO


def parse_vcf(vcf_content: str) -> list[dict]:
    """Парсит VCF файл и возвращает список контактов."""
    contacts = []
    vcf = vobject.readOne(StringIO(vcf_content))

    if not vcf:
        return contacts

    # Если несколько контактов в одном файле
    if hasattr(vcf, 'contents'):
        for item in vcf.contents:
            if isinstance(item, vobject.vCard):
                contacts.append(_parse_vcard(item))
    else:
        contacts.append(_parse_vcard(vcf))

    return contacts


def _parse_vcard(vcard: vobject.vCard) -> dict:
    """Парсит отдельный vCard."""
    contact = {
        "name": None,
        "phone": None,
        "email": None,
        "notes": None,
        "organization": None,
        "title": None,
        "birthday": None,
    }

    # Имя
    if hasattr(vcard, 'fn'):
        contact["name"] = vcard.fn.value

    # Телефон
    if hasattr(vcard, 'tel'):
        if isinstance(vcard.tel, list):
            contact["phone"] = vcard.tel[0].value if vcard.tel else None
        else:
            contact["phone"] = vcard.tel.value if vcard.tel else None

    # Email
    if hasattr(vcard, 'email'):
        if isinstance(vcard.email, list):
            contact["email"] = vcard.email[0].value if vcard.email else None
        else:
            contact["email"] = vcard.email.value if vcard.email else None

    # Заметки
    if hasattr(vcard, 'note'):
        contact["notes"] = vcard.note.value if vcard.note else None

    # Организация
    if hasattr(vcard, 'org'):
        if isinstance(vcard.org, list):
            contact["organization"] = vcard.org[0].value if vcard.org else None
        else:
            contact["organization"] = vcard.org.value if vcard.org else None

    # Должность
    if hasattr(vcard, 'title'):
        contact["title"] = vcard.title.value if vcard.title else None

    # День рождения
    if hasattr(vcard, 'bday'):
        contact["birthday"] = vcard.bday.value if vcard.bday else None

    return contact
