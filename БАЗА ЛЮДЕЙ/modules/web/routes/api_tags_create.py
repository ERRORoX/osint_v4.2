"""API: создать тег."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.create_tag import create_tag

def api_tags_create():
    body = request.json or {}
    try:
        tag_id = create_tag(body.get("name", ""), body.get("color", "#3b82f6"))
        return jsonify({"id": tag_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
