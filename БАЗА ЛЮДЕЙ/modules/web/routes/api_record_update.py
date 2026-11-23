"""API: изменить запись."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.update_record import update_record

def api_record_update(record_id: int):
    body = request.json or {}
    try:
        update_record(record_id, **body)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
