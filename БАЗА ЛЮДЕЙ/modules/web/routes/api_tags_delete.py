"""API: удалить тег."""
from __future__ import annotations
from flask import jsonify
from modules.db.delete_tag import delete_tag

def api_tags_delete(tag_id: int):
    delete_tag(tag_id)
    return jsonify({"ok": True})
