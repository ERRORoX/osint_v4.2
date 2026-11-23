"""API: удалить контакт."""
from __future__ import annotations
from flask import jsonify
from modules.db.delete_person import delete_person

def api_people_delete(person_id: int):
    delete_person(person_id)
    return jsonify({"ok": True})
