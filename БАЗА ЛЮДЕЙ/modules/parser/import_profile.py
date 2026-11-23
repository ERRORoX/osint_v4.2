"""Импорт анкеты: автопривязка или запрос «Чьи данные?»."""
from __future__ import annotations

from typing import Optional

from modules.db.apply_profile import apply_profile
from modules.db.find_person_candidates import find_person_candidates
from modules.parser.import_text import import_text as import_plain_text
from modules.parser.parse_profile import is_structured_profile, parse_profile


def import_profile(
    raw_text: str,
    person_id: Optional[int] = None,
    force_new: bool = False,
    default_phone: Optional[str] = None,
) -> dict:
    """
    Возвращает:
      - ok + result — данные сохранены
      - need_confirm + profile + candidates — нужно выбрать человека
      - или обычный import_text для неструктурированного текста
    """
    text = (raw_text or "").strip()
    if not text:
        return {"error": "Пустой текст"}

    if not is_structured_profile(text) and person_id is None and not force_new:
        return {"mode": "plain", **import_plain_text(text, default_phone)}

    profile = parse_profile(text)
    if default_phone and not profile.get("phone"):
        profile["phone"] = default_phone
        profile["phones"] = [default_phone] + list(profile.get("phones") or [])

    if force_new:
        if not profile.get("phone") and not default_phone:
            return {
                "mode": "profile",
                "ok": False,
                "need_confirm": True,
                "profile": profile,
                "candidates": [],
                "message": "Для нового контакта нужен телефон — укажите его в тексте или в поле «телефон по умолчанию»",
            }
        result = apply_profile(profile, person_id=None)
        return {"mode": "profile", "ok": True, "need_confirm": False, "profile": profile, "result": result}

    if person_id is not None:
        result = apply_profile(profile, person_id=person_id)
        return {"mode": "profile", "ok": True, "need_confirm": False, "profile": profile, "result": result}

    candidates = find_person_candidates(profile)

    if len(candidates) == 1 and profile.get("phone"):
        result = apply_profile(profile, person_id=candidates[0]["id"])
        return {
            "mode": "profile",
            "ok": True,
            "need_confirm": False,
            "auto_matched": True,
            "profile": profile,
            "candidates": candidates,
            "result": result,
        }

    if len(candidates) == 0 and profile.get("phone"):
        result = apply_profile(profile, person_id=None)
        return {
            "mode": "profile",
            "ok": True,
            "need_confirm": False,
            "auto_created": True,
            "profile": profile,
            "candidates": [],
            "result": result,
        }

    return {
        "mode": "profile",
        "ok": False,
        "need_confirm": True,
        "profile": profile,
        "candidates": candidates,
        "message": "Укажите, чьи это данные: выберите контакт или создайте нового",
    }
