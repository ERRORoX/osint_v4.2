"""
Совместимость: старый импорт `from app import create_app`.

Реальный код лежит в modules/web/.
"""
from modules.web.create_app import create_app

__all__ = ["create_app"]
