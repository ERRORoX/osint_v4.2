"""API: обновить контакт и его теги."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.update_person import update_person
from modules.db.set_person_tags import set_person_tags

def api_people_update(person_id: int):
    body = request.json or {}
    try:
        tag_ids = body.pop("tag_ids", None)
        update_person(person_id, **body)
        if tag_ids is not None:
            set_person_tags(person_id, tag_ids)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
