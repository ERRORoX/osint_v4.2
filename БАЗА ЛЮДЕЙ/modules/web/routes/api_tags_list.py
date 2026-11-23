"""API: список тегов."""
from __future__ import annotations
from flask import jsonify
from modules.db.get_all_tags import get_all_tags

def api_tags_list():
    return jsonify(get_all_tags())
