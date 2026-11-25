"""API: добавить соцпрофиль вручную."""
from __future__ import annotations

from flask import jsonify, request

from modules.db.add_social_profile import add_social_profile
from modules.db.get_person import get_person


def api_social_add(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    body = request.json or {}
    platform = (body.get("platform") or "").strip()
    if not platform:
        return jsonify({"error": "Укажите платформу"}), 400
    title = str(body.get("title") or "").strip()
    url = str(body.get("url") or "").strip()
    extra = str(body.get("extra") or "").strip()
    raw = str(body.get("raw") or "").strip()
    if not any((url, extra, raw, title and title.casefold() != platform.casefold())):
        return jsonify({"error": "Укажите ссылку, ID, имя пользователя или другое значение профиля"}), 400
    try:
        sid = add_social_profile(
            person_id,
            platform=platform,
            title=title,
            url=url,
            extra=extra,
            raw=raw,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"id": sid})
