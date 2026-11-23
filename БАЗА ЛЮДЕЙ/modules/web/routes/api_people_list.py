"""API: список контактов (поиск / сортировка / тег)."""
from __future__ import annotations
from flask import jsonify, request
from modules.db.get_all_people import get_all_people

def api_people_list():
    search = request.args.get("search", "")
    sort = request.args.get("sort", "updated")
    tag = request.args.get("tag")
    tag_id = int(tag) if tag and str(tag).isdigit() else None
    favorite_only = request.args.get("favorite", "").lower() in ("1", "true", "yes")
    return jsonify(get_all_people(search, sort, tag_id, favorite_only))
