"""API: добавить дополнительный телефон."""
from __future__ import annotations

from flask import jsonify, request

from modules.db.add_extra_phone import add_extra_phone
from modules.db.get_person import get_person


def api_extra_phone_add(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    body = request.json or {}
    try:
        phone_id = add_extra_phone(person_id, body.get("phone", ""), body.get("label", ""))
        return jsonify({"id": phone_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
