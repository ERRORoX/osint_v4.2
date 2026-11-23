"""
Совместимость: старый импорт `import database`.

Реальный код лежит в modules/db/ — по одному файлу на функцию.
"""
from modules.db import *  # noqa: F401,F403
from modules.db import __all__  # noqa: F401
