"""API поиска и безопасного объединения дубликатов."""
from __future__ import annotations

from flask import jsonify, request
from modules.db.find_duplicates import find_duplicates
from modules.db.merge_people import merge_people


def api_duplicates():
    try:
        return jsonify(find_duplicates())
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_duplicates_merge():
    body = request.get_json(silent=True) or {}
    try:
        keep_id = int(body.get("keep_id"))
        merge_ids = [int(value) for value in body.get("merge_ids", [])]
    except (TypeError, ValueError):
        return jsonify({"error": "Укажите корректные keep_id и merge_ids"}), 400

    merge_ids = list(dict.fromkeys(merge_ids))
    if not merge_ids or keep_id in merge_ids:
        return jsonify({"error": "Выберите профили для объединения; основной профиль не должен повторяться"}), 400

    merged = []
    try:
        for source_id in merge_ids:
            result = merge_people(source_id, keep_id)
            merged.append(result["source_id"])
        return jsonify({"ok": True, "target_id": keep_id, "merged": len(merged), "merged_ids": merged})
    except Exception as e:
        return jsonify({"error": str(e), "merged_ids": merged}), 400
