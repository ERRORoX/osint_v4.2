"""Фоновый поток для автоматического бэкапа."""
from __future__ import annotations

import threading
import time
import config
from modules.db.auto_backup import auto_backup


def start_auto_backup_thread() -> threading.Thread:
    """Запускает фоновый поток для авто-бэкапа."""

    def backup_loop():
        while True:
            try:
                auto_backup()
            except Exception:
                pass
            time.sleep(config.AUTO_BACKUP_INTERVAL)

    if not config.AUTO_BACKUP_ENABLED:
        return None

    thread = threading.Thread(target=backup_loop, daemon=True, name="AutoBackup")
    thread.start()
    return thread
