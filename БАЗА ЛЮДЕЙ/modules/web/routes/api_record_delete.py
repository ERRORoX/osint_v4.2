"""API: удалить запись."""
from __future__ import annotations
from flask import jsonify
from modules.db.delete_record import delete_record

def api_record_delete(record_id: int):
    delete_record(record_id)
    return jsonify({"ok": True})
