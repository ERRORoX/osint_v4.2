"""Сохраняет разобранный профиль в базу к конкретному человеку."""
from __future__ import annotations

from typing import Optional

from modules.db.add_alias import add_alias
from modules.db.add_extra_phone import add_extra_phone
from modules.db.add_record import add_record
from modules.db.add_social_profile import add_social_profile
from modules.db.find_person_by_phone import find_person_by_phone
from modules.db.get_or_create_person import get_or_create_person
from modules.db.normalize_phone import normalize_phone
from modules.db.update_person import update_person


def apply_profile(profile: dict, person_id: Optional[int] = None) -> dict:
    """
    Привязывает профиль к person_id.
    Если person_id не задан — создаёт/находит по телефону.
    """
    raw_phone = profile.get("phone")
    # Защита: если из парсера пришел список телефонов, берем первый как основной
    phone = raw_phone[0] if isinstance(raw_phone, list) and raw_phone else raw_phone
    
    if person_id is None:
        if not phone:
            raise ValueError("Нет телефона и не выбран контакт — укажите, чьи это данные")
        existed = find_person_by_phone(phone)
        person_id = get_or_create_person(phone, profile.get("name"))
        created = existed is None
    else:
        created = False
        if phone:
            try:
                update_person(person_id, phone=phone)
            except Exception:
                pass

    fields = {}
    for f in ["name", "operator", "country", "region", "birth_date", "age", "email", "city", "address", "max", "bank"]:
        if profile.get(f) is not None:
            fields[f] = profile[f]
            
    if fields:
        update_person(person_id, **fields)

    extra_added = 0
    main_phone = normalize_phone(phone) if phone else None
    
    for extra in profile.get("phones") or []:
        extra_n = normalize_phone(extra)
        if extra_n and extra_n != main_phone:
            try:
                add_extra_phone(person_id, extra_n, "из анкеты")
                extra_added += 1
            except ValueError:
                pass

    for alias in profile.get("phonebook_aliases") or []:
        add_alias(person_id, alias, source="phonebook")

    social_added = 0
    for s in profile.get("social") or []:
        # Безопасное добавление: логика внутри add_social_profile должна контролировать UNIQUE(url, person_id)
        try:
            add_social_profile(
                person_id,
                platform=s.get("platform") or "other",
                title=s.get("title") or "",
                url=s.get("url") or "",
                extra=s.get("extra") or "",
                raw=s.get("raw") or "",
            )
            social_added += 1
        except Exception:
            # Игнорируем дубликаты урлов, если они уже привязаны к этому пользователю
            pass

    summary_parts = []
    if profile.get("operator"): summary_parts.append(f"Оператор: {profile['operator']}")
    if profile.get("country"): summary_parts.append(f"Страна: {profile['country']}")
    if profile.get("birth_date"): summary_parts.append(f"ДР: {profile['birth_date']}")
    if profile.get("age") is not None: summary_parts.append(f"Возраст: {profile['age']}")
    
    for s in profile.get("social") or []:
        summary_parts.append(f"{s.get('platform')}: {s.get('title')} {s.get('url') or ''}".strip())
    if profile.get("phonebook_aliases"):
        summary_parts.append("Книги: " + ", ".join(profile["phonebook_aliases"]))

    record_id = add_record(
        person_id=person_id,
        text="\n".join(summary_parts) if summary_parts else (profile.get("name") or "Импорт профиля"),
        category="info",
        raw_text=profile.get("raw"),
    )

    return {
        "person_id": person_id,
        "created": created,
        "social_added": social_added,
        "aliases_added": len(profile.get("phonebook_aliases") or []),
        "extra_phones_added": extra_added,
        "record_id": record_id,
        "phone": main_phone,
    }
