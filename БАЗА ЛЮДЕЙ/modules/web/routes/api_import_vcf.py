"""API: импорт VCF файлов."""
from __future__ import annotations

from flask import jsonify, request
from modules.parser.parse_vcf import parse_vcf
from modules.db.get_or_create_person import get_or_create_person
from modules.db.update_person import update_person
from modules.db.add_extra_phone import add_extra_phone
from modules.db.log_action import log_action


def api_import_vcf():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Файл не выбран"}), 400
    if not file.filename.lower().endswith((".vcf", ".vcard")):
        return jsonify({"error": "Формат файла должен быть .vcf или .vcard"}), 400

    try:
        contacts = parse_vcf(file.read().decode("utf-8-sig", errors="ignore"))
        if not contacts:
            return jsonify({"error": "Не найдено контактов в файле"}), 400

        imported = 0
        skipped = 0
        extra_numbers = 0
        for contact in contacts:
            phones = list(dict.fromkeys(p.strip() for p in contact.get("phones", []) if p and p.strip()))
            if not phones:
                skipped += 1
                continue

            person_id = get_or_create_person(phones[0], contact.get("name"))
            update_person(
                person_id,
                email="; ".join(contact.get("emails", [])) or contact.get("email") or "",
                notes=contact.get("notes") or "",
            )
            for phone in phones[1:]:
                if add_extra_phone(person_id, phone, "Импорт с телефона"):
                    extra_numbers += 1

            log_action("import_vcf", "person", person_id, None, contact)
            imported += 1

        return jsonify({
            "ok": True,
            "imported": imported,
            "skipped_without_phone": skipped,
            "extra_phones_added": extra_numbers,
            "total": len(contacts),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400
