"""API: создать резервную копию базы."""
from __future__ import annotations
import os
from flask import jsonify
from modules.db.backup_database import backup_database

def api_backup():
    try:
        path = backup_database()
        return jsonify({"ok": True, "path": path, "filename": os.path.basename(path)})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
