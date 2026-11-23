"""Устанавливает недостающие Python-пакеты при запуске."""
from __future__ import annotations
import subprocess
import sys

REQUIRED = ("flask",)
OPTIONAL = ("openpyxl", "waitress")

def ensure_packages() -> None:
    missing = []
    for pkg in REQUIRED + OPTIONAL:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if not missing:
        return
    print(f"[PeopleDB] Установка пакетов: {', '.join(missing)}")
    cmd = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *missing]
    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError:
        subprocess.check_call(cmd + ["--break-system-packages"])
