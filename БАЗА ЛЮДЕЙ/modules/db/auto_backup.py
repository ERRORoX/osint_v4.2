"""Автоматический бэкап с вращением файлов."""
from __future__ import annotations

import os
import shutil
from datetime import datetime
import config
from modules.db.backup_database import backup_database


def auto_backup() -> str | None:
    """Создаёт автоматический бэкап и удаляет старые."""
    if not config.AUTO_BACKUP_ENABLED:
        return None

    try:
        filename = backup_database()

        # Вращение бэкапов - удаляем старые
        backups_dir = config.BACKUP_DIR
        if not os.path.exists(backups_dir):
            return filename

        # Получаем все файлы бэкапов и сортируем по времени изменения
        backups = []
        for f in os.listdir(backups_dir):
            if f.endswith(".db"):
                path = os.path.join(backups_dir, f)
                backups.append((path, os.path.getmtime(path)))

        # Сортируем по времени (старые первые)
        backups.sort(key=lambda x: x[1])

        # Удаляем старые, оставляем только последние N
        keep_count = config.AUTO_BACKUP_KEEP_COUNT
        if len(backups) > keep_count:
            for path, _ in backups[:len(backups) - keep_count]:
                try:
                    os.remove(path)
                except OSError:
                    pass

        return filename
    except Exception:
        return None
