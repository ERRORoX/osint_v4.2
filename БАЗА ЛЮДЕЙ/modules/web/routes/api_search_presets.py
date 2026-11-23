"""API: пресеты поиска."""
from __future__ import annotations

from flask import jsonify, request
from modules.db.search_presets import create_search_preset, get_search_presets, delete_search_preset


def api_search_presets():
    try:
        presets = get_search_presets()
        return jsonify(presets)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_search_preset_create():
    body = request.json or {}
    name = body.get("name")
    search = body.get("search", "")
    sort = body.get("sort", "updated")
    tag_id = body.get("tag_id")

    if not name:
        return jsonify({"error": "Укажите название пресета"}), 400

    try:
        preset_id = create_search_preset(name, search, sort, tag_id)
        return jsonify({"ok": True, "id": preset_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_search_preset_delete(preset_id: int):
    try:
        delete_search_preset(preset_id)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
