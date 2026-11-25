"""
Инструмент Sherlock — поиск имени пользователя в соцсетях.
Приоритет: папка tools/sherlock, затем системный sherlock-project.
"""
import os
import importlib.util
import re
import shutil
import subprocess
import sys
from typing import Any

from tools.base import ToolBase

_ANSI = re.compile(r"\x1b\[[?0-9;]*[a-zA-Z]")
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _strip_ansi(text: str) -> str:
    return _ANSI.sub("", text)


def _ensure_sherlock(timeout_sec: int = 900) -> tuple[bool, str]:
    """Install Sherlock into the active panel interpreter when it is missing."""
    try:
        check = subprocess.run(
            [sys.executable, "-m", "pip", "show", "sherlock-project"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        if check.returncode == 0 and importlib.util.find_spec("sherlock_project"):
            return True, ""
        install = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "sherlock-project"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_sec,
        )
        if install.returncode != 0:
            return False, (install.stderr or install.stdout or "pip install sherlock-project завершился с ошибкой")[-5000:]
        return True, ""
    except subprocess.TimeoutExpired:
        return False, "Установка Sherlock превысила допустимое время ожидания."
    except Exception as exc:
        return False, str(exc)


def _run_sherlock(username: str, timeout_sec: int = 240) -> tuple[str, str, int]:
    username = (username or "").strip()
    if not username or " " in username:
        return "", "Укажите одно имя пользователя без пробелов.", -1

    # Use the repository's bundled site database. Without --local Sherlock
    # downloads data.json from data.sherlockproject.xyz on every cold start.
    tool_dir = os.path.join(_ROOT, "tools", "sherlock")
    if not os.path.isfile(os.path.join(tool_dir, "sherlock_project", "resources", "data.json")):
        return "", "Локальная база сайтов Sherlock не найдена.", -1

    cmd = [
        sys.executable, "-m", "sherlock_project", username,
        "--local", "--print-all", "--timeout", "8", "--no-color",
    ]
    try:
        proc = subprocess.run(
            cmd, cwd=tool_dir, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout_sec,
            env={**os.environ, "PYTHONPATH": tool_dir},
        )
        out = _strip_ansi(proc.stdout or "")
        err = _strip_ansi(proc.stderr or "")
        return out, err, proc.returncode
    except subprocess.TimeoutExpired as exc:
        out = _strip_ansi(exc.stdout or "") if isinstance(exc.stdout, str) else ""
        err = _strip_ansi(exc.stderr or "") if isinstance(exc.stderr, str) else ""
        return out, (err + "\\nПоиск Sherlock превысил лимит времени.").strip(), -1
    except FileNotFoundError:
        return "", "Не найден Python-модуль Sherlock. Проверьте его зависимости.", -1
    except Exception as exc:
        return "", str(exc), -1


class ToolSherlock(ToolBase):
    @property
    def tool_id(self) -> str:
        return "sherlock"

    @property
    def name(self) -> str:
        return "Sherlock"

    @property
    def description(self) -> str:
        return "Поиск имени пользователя в сотнях соцсетей."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        username = (params.get("username") or "").strip()
        if not username:
            return {"success": False, "error": "Укажите имя пользователя."}
        if " " in username:
            return {"success": False, "error": "Введите одно имя пользователя без пробелов."}

        timeout = min(max(int(params.get("timeout", 240) or 240), 60), 360)
        out, err, code = _run_sherlock(username, timeout_sec=timeout)
        combined = (out + "\n" + err).strip()
        return {
            "success": code == 0,
            "output": combined or "Нет результатов или ошибка.",
        }
