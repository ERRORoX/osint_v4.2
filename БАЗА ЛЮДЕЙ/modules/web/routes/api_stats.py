"""API: статистика базы."""
from __future__ import annotations
from flask import jsonify
from modules.db.get_stats import get_stats

def api_stats():
    return jsonify(get_stats())
