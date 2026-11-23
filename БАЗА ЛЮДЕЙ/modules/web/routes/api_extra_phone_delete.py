"""API: удалить дополнительный телефон."""
from __future__ import annotations

from flask import jsonify

from modules.db.delete_extra_phone import delete_extra_phone


def api_extra_phone_delete(phone_id: int):
    delete_extra_phone(phone_id)
    return jsonify({"ok": True})
