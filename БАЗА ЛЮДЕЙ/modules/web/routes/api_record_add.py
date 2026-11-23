"""API: добавить запись к контакту."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.get_person import get_person
from modules.db.add_record import add_record

def api_record_add(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    body = request.json or {}
    text = (body.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Введите текст записи"}), 400
    rid = add_record(
        person_id=person_id,
        text=text,
        record_date=body.get("record_date") or None,
        record_time=body.get("record_time") or None,
        category=body.get("category") or "info",
    )
    return jsonify({"id": rid})
