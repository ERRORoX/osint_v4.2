"""API: поиск и слияние дубликатов."""
from __future__ import annotations

from flask import jsonify
from modules.db.find_duplicates import find_duplicates
from modules.db.delete_person import delete_person
from modules.db.get_person import get_person


def api_duplicates():
    try:
        duplicates = find_duplicates()
        return jsonify(duplicates)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_duplicates_merge():
    from flask import request

    body = request.json or {}
    keep_id = body.get("keep_id")
    merge_ids = body.get("merge_ids", [])

    if not keep_id or not merge_ids:
        return jsonify({"error": "Укажите keep_id и merge_ids"}), 400

    try:
        # Получаем данные контакта, который оставляем
        keep_person = get_person(keep_id)
        if not keep_person:
            return jsonify({"error": "Контакт не найден"}), 404

        # Удаляем дубликаты
        for merge_id in merge_ids:
            delete_person(merge_id)

        return jsonify({"ok": True, "merged": len(merge_ids)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
