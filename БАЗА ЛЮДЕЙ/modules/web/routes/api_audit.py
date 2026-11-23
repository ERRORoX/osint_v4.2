"""API: история изменений."""
from __future__ import annotations

from flask import jsonify, request
from modules.db.get_audit_log import get_audit_log


def api_audit_log():
    entity_type = request.args.get("entity_type")
    entity_id = request.args.get("entity_id")
    limit = request.args.get("limit", "100")

    entity_id = int(entity_id) if entity_id and str(entity_id).isdigit() else None
    limit = int(limit) if str(limit).isdigit() else 100

    try:
        logs = get_audit_log(entity_type, entity_id, limit)
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
