"""API: загрузить/удалить аватар контакта."""
from __future__ import annotations
import os
import uuid
from flask import jsonify, request
import config
from modules.db.get_person import get_person
from modules.db.get_connection import get_connection
from modules.web.allowed_file import allowed_file
from modules.web.image_utils import normalize_image_orientation

def api_avatar_upload(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Файл не выбран"}), 400
    if not allowed_file(file.filename, "photo"):
        return jsonify({"error": "Формат не поддерживается"}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    path = os.path.join(config.UPLOAD_DIR, "avatars", filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as output:
        output.write(normalize_image_orientation(file.read(), file.filename))

    with get_connection() as conn:
        # Удаляем старый аватар если есть
        old = conn.execute("SELECT avatar FROM people WHERE id = ?", (person_id,)).fetchone()
        if old and old["avatar"]:
            old_path = os.path.join(config.UPLOAD_DIR, "avatars", old["avatar"])
            if os.path.exists(old_path):
                os.remove(old_path)
        conn.execute(
            "UPDATE people SET avatar = ?, updated_at = datetime('now','localtime') WHERE id = ?",
            (filename, person_id),
        )
    return jsonify({"ok": True, "filename": filename})

def api_avatar_delete(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    with get_connection() as conn:
        old = conn.execute("SELECT avatar FROM people WHERE id = ?", (person_id,)).fetchone()
        if old and old["avatar"]:
            old_path = os.path.join(config.UPLOAD_DIR, "avatars", old["avatar"])
            if os.path.exists(old_path):
                os.remove(old_path)
        conn.execute(
            "UPDATE people SET avatar = NULL, updated_at = datetime('now','localtime') WHERE id = ?",
            (person_id,),
        )
    return jsonify({"ok": True})
