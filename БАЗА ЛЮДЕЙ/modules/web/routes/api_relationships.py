"""API: управление связями между контактами."""
from __future__ import annotations

from flask import jsonify, request
from modules.db.add_relationship import add_relationship
from modules.db.delete_relationship import delete_relationship
from modules.db.get_relationships import get_relationships
from modules.db.auto_detect_relationships import auto_detect_relationships


def api_relationships_add(person_id: int):
    body = request.json or {}
    related_person_id = body.get("related_person_id")
    relationship_type = body.get("relationship_type", "related")
    notes = body.get("notes", "")

    if not related_person_id:
        return jsonify({"error": "Укажите related_person_id"}), 400

    try:
        relationship_id = add_relationship(person_id, related_person_id, relationship_type, notes)
        return jsonify({"ok": True, "id": relationship_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_relationships_list(person_id: int):
    try:
        relationships = get_relationships(person_id)
        return jsonify(relationships)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_relationships_delete(relationship_id: int):
    try:
        delete_relationship(relationship_id)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_relationships_auto_detect():
    try:
        suggestions = auto_detect_relationships()
        return jsonify({"suggestions": suggestions})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
