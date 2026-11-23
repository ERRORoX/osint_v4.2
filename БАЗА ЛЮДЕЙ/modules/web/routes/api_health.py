"""Проверка, что сервер жив."""
from __future__ import annotations
import os
from flask import jsonify
import config

def api_health():
    return jsonify({
        "ok": True,
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "db": os.path.isfile(config.DB_PATH),
    })
