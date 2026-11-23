"""API: массовые операции."""
from __future__ import annotations

from flask import jsonify, request, send_file
import io
import csv
from modules.db.set_person_tags import set_person_tags
from modules.db.get_export_rows import get_export_rows


def api_batch_tags():
    body = request.json or {}
    person_ids = body.get("person_ids", [])
    tag_ids = body.get("tag_ids", [])

    if not person_ids:
        return jsonify({"error": "Укажите person_ids"}), 400

    try:
        for person_id in person_ids:
            set_person_tags(person_id, tag_ids)
        return jsonify({"ok": True, "updated": len(person_ids)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_batch_export():
    body = request.json or {}
    person_ids = body.get("person_ids", [])
    format_type = body.get("format", "csv")

    if not person_ids:
        return jsonify({"error": "Укажите person_ids"}), 400

    try:
        rows = get_export_rows()

        # Фильтруем по person_ids
        if person_ids:
            person_ids_set = set(person_ids)
            rows = [r for r in rows if r.get("person_id") in person_ids_set]

        if format_type == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["Имя", "Телефон", "Email", "Оператор", "Страна", "Город", "Теги", "Записи", "Заметки"])
            for r in rows:
                writer.writerow([
                    r.get("name", ""),
                    r.get("phone", ""),
                    r.get("email", ""),
                    r.get("operator", ""),
                    r.get("country", ""),
                    r.get("city", ""),
                    r.get("tags", ""),
                    r.get("records_count", 0),
                    r.get("notes", ""),
                ])
            output.seek(0)
            return send_file(
                io.BytesIO(output.getvalue().encode("utf-8")),
                mimetype="text/csv",
                as_attachment=True,
                download_name="people_batch_export.csv",
            )

        return jsonify({"error": "Неподдерживаемый формат"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 400
