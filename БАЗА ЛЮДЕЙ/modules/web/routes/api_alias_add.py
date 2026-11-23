"""API: добавить псевдоним."""
from __future__ import annotations

from flask import jsonify, request

from modules.db.add_alias import add_alias
from modules.db.get_person import get_person


def api_alias_add(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    body = request.json or {}
    alias = (body.get("alias") or "").strip()
    if not alias:
        return jsonify({"error": "Укажите псевдоним"}), 400
    aid = add_alias(person_id, alias, body.get("source") or "manual")
    return jsonify({"id": aid})
