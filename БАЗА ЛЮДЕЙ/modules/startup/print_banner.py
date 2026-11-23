"""Печатает стартовое сообщение в терминал."""
from __future__ import annotations
import config

def print_banner(url: str) -> None:
    print()
    print("=" * 52)
    print(f"  {config.APP_NAME} v{config.APP_VERSION}")
    print(f"  База:     {config.DB_PATH}")
    print(f"  Медиа:    {config.UPLOAD_DIR}")
    print(f"  Адрес:    {url}")
    print("=" * 52)
    print("  Остановка: Ctrl+C")
    print()
