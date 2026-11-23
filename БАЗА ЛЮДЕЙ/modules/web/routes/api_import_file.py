"""API: импорт из .txt / .csv файла."""
from __future__ import annotations

from flask import jsonify, request

from modules.parser.import_profile import import_profile


def api_import_file():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Выберите файл"}), 400
    raw = file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1251", errors="replace")
    if not text.strip():
        return jsonify({"error": "Файл пустой"}), 400
    person_id = request.form.get("person_id")
    if person_id:
        try:
            person_id = int(person_id)
        except ValueError:
            return jsonify({"error": "Неверный person_id"}), 400
    else:
        person_id = None
    result = import_profile(
        text,
        person_id=person_id,
        force_new=request.form.get("force_new") in ("1", "true", "on"),
        default_phone=request.form.get("default_phone") or None,
    )
    if result.get("error") and not result.get("need_confirm"):
        return jsonify(result), 400
    return jsonify(result)
