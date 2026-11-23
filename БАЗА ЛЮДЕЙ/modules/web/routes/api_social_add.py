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
    sid = add_social_profile(
        person_id,
        platform=platform,
        title=body.get("title") or "",
        url=body.get("url") or "",
        extra=body.get("extra") or "",
        raw=body.get("raw") or "",
    )
    return jsonify({"id": sid})
