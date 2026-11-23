"""API: аналитика по контактам."""
from __future__ import annotations

from flask import jsonify
from modules.db.get_analytics import get_analytics


def api_analytics():
    try:
        analytics = get_analytics()
        return jsonify(analytics)
    except Exception as e:
        return jsonify({"error": str(e)}), 400
