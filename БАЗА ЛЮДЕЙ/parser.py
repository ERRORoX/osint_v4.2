"""
Совместимость: старый импорт `from parser import ...`.

Реальный код лежит в modules/parser/ — по одному файлу на функцию.
"""
from modules.parser import *  # noqa: F401,F403
from modules.parser import __all__  # noqa: F401
