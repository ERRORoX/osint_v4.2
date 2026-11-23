"""API: удалить псевдоним."""
from __future__ import annotations

from flask import jsonify

from modules.db.delete_alias import delete_alias


def api_alias_delete(alias_id: int):
    delete_alias(alias_id)
    return jsonify({"ok": True})
