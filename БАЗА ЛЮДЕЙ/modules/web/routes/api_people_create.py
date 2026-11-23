"""API: создать контакт."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.get_or_create_person import get_or_create_person
from modules.db.update_person import update_person
from modules.db.set_person_tags import set_person_tags
from modules.db.log_action import log_action

def api_people_create():
    body = request.json or {}
    phone = body.get("phone")
    if not phone:
        return jsonify({"error": "Укажите телефон"}), 400
    person_id = get_or_create_person(phone, body.get("name"))
    update_person(
        person_id,
        email=body.get("email") or "",
        notes=body.get("notes") or "",
        name=body.get("name"),
    )
    if body.get("tag_ids"):
        set_person_tags(person_id, body["tag_ids"])
    log_action("create", "person", person_id, None, body)
    return jsonify({"id": person_id})
