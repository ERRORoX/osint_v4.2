"""API: импорт VCF файлов."""
from __future__ import annotations

from flask import jsonify, request
from modules.parser.parse_vcf import parse_vcf
from modules.db.get_or_create_person import get_or_create_person
from modules.db.update_person import update_person
from modules.db.log_action import log_action


def api_import_vcf():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Файл не выбран"}), 400

    if not file.filename.lower().endswith(('.vcf', '.vcard')):
        return jsonify({"error": "Формат файла должен быть .vcf или .vcard"}), 400

    try:
        vcf_content = file.read().decode("utf-8", errors="ignore")
        contacts = parse_vcf(vcf_content)

        if not contacts:
            return jsonify({"error": "Не найдено контактов в файле"}), 400

        imported = 0
        for contact in contacts:
            if not contact.get("phone"):
                continue

            person_id = get_or_create_person(contact["phone"], contact.get("name"))

            update_person(
                person_id,
                email=contact.get("email") or "",
                notes=contact.get("notes") or "",
            )

            log_action("import_vcf", "person", person_id, None, contact)
            imported += 1

        return jsonify({
            "ok": True,
            "imported": imported,
            "total": len(contacts),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400
