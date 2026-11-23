"""
Конфигурация приложения PeopleDB.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HOST = os.environ.get("PEOPLEDB_HOST", "127.0.0.1")
PORT = int(os.environ.get("PEOPLEDB_PORT", "5000"))
DEBUG = os.environ.get("PEOPLEDB_DEBUG", "").lower() in ("1", "true", "yes")

DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "people.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")

MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100 MB

ALLOWED_MEDIA = {
    "photo": {"jpg", "jpeg", "png", "gif", "webp", "bmp", "heic"},
    "voice": {"mp3", "ogg", "wav", "m4a", "aac", "opus", "webm", "flac"},
    "video": {"mp4", "avi", "mkv", "mov", "webm", "wmv", "m4v"},
}

MEDIA_SUBDIR = {
    "photo": "photos",
    "voice": "voice",
    "video": "video",
    "avatar": "avatars",
}

APP_NAME = "PeopleDB"
APP_VERSION = "1.2.0"

# Автоматический бэкап
AUTO_BACKUP_ENABLED = os.environ.get("AUTO_BACKUP", "true").lower() in ("1", "true", "yes")
AUTO_BACKUP_INTERVAL = int(os.environ.get("AUTO_BACKUP_INTERVAL", "3600"))  # секунд (по умолчанию 1 час)
AUTO_BACKUP_KEEP_COUNT = int(os.environ.get("AUTO_BACKUP_KEEP_COUNT", "10"))  # сколько бэкапов хранить
