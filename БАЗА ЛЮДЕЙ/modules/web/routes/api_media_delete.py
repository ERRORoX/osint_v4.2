"""API: удалить медиафайл."""
from __future__ import annotations
from flask import jsonify
from modules.db.delete_media import delete_media

def api_media_delete(media_id: int):
    delete_media(media_id)
    return jsonify({"ok": True})
