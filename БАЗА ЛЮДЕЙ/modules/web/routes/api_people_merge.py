"""API: слить два контакта."""
from __future__ import annotations

from flask import jsonify, request

from modules.db.merge_people import merge_people


def api_people_merge():
    body = request.json or {}
    try:
        source_id = int(body.get("source_id"))
        target_id = int(body.get("target_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Укажите source_id и target_id"}), 400
    try:
        result = merge_people(source_id, target_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
