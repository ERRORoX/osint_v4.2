"""API: импорт текста / анкеты в базу."""
from __future__ import annotations

from flask import jsonify, request
from modules.parser.import_profile import import_profile


def api_import():
    body = request.json or {}
    text = body.get("text", "")
    if not str(text).strip():
        return jsonify({"error": "Вставьте текст для импорта"}), 400

    person_id = body.get("person_id")
    if person_id is not None:
        try:
            person_id = int(person_id)
        except (TypeError, ValueError):
            return jsonify({"error": "Неверный формат person_id"}), 400

    try:
        result = import_profile(
            text,
            person_id=person_id,
            force_new=bool(body.get("force_new")),
            default_phone=body.get("default_phone"),
        )
        
        # Если в результате пришла ошибка верхнего уровня (и это не штатный запрос подтверждения)
        if "error" in result and not result.get("need_confirm"):
            return jsonify(result), 400
            
        # Если это штатный запрос подтверждения "Чьи данные?", отдаем с флагом успеха, 
        # так как это логически правильное разветвление сценария для JS
        return jsonify(result), 200

    except Exception as e:
        # Ловим любые непредвиденные падения базы данных или парсера
        return jsonify({
            "error": f"Внутренняя ошибка при обработке данных: {str(e)}",
            "mode": "error"
        }), 500
