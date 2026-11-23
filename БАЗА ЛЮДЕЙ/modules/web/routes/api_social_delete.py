"""API: удалить соцпрофиль."""
from __future__ import annotations

from flask import jsonify

from modules.db.delete_social_profile import delete_social_profile


def api_social_delete(social_id: int):
    delete_social_profile(social_id)
    return jsonify({"ok": True})
