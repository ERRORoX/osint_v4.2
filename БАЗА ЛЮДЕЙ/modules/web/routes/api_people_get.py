"""API: получить один контакт."""
from __future__ import annotations
from flask import jsonify
from modules.db.get_person import get_person

def api_people_get(person_id: int):
    data = get_person(person_id)
    if not data:
        return jsonify({"error": "Контакт не найден"}), 404
    return jsonify(data)
