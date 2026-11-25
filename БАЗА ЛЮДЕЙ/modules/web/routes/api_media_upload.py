"""API: загрузить фото / голос / видео к контакту."""
from __future__ import annotations
import os
import uuid
from flask import jsonify, request
import config
from modules.db.get_person import get_person
from modules.db.add_media import add_media
from modules.web.allowed_file import allowed_file
from modules.web.image_utils import normalize_image_orientation

def api_media_upload(person_id: int):
    if not get_person(person_id):
        return jsonify({"error": "Контакт не найден"}), 404
    media_type = request.form.get("media_type", "photo")
    if media_type not in config.ALLOWED_MEDIA:
        return jsonify({"error": "Неверный тип медиа"}), 400
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Файл не выбран"}), 400
    if not allowed_file(file.filename, media_type):
        return jsonify({"error": f"Формат не поддерживается для {media_type}"}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    subdir = config.MEDIA_SUBDIR[media_type]
    path = os.path.join(config.UPLOAD_DIR, subdir, filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    content = normalize_image_orientation(file.read(), file.filename) if media_type == "photo" else file.read()
    with open(path, "wb") as output:
        output.write(content)
    caption = request.form.get("caption", "")
    media_id = add_media(person_id, media_type, filename, file.filename, caption)
    return jsonify({"ok": True, "id": media_id, "filename": filename})
