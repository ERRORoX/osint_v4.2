"""
Инструмент Blackbird (p1ngul1n0) — поиск аккаунтов по имени пользователя на 600+ платформах (WhatsMyName).
Запуск Python blackbird.py из tools/blackbird.
"""
import os
import re
import subprocess
import sys
from typing import Any

from tools.base import ToolBase
from tools.dependency_lock import serialized_install

_ANSI = re.compile(r"\x1b\[[?0-9;]*[a-zA-Z]")
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _strip_ansi(text: str) -> str:
    return _ANSI.sub("", text)


@serialized_install
def _ensure_blackbird_dependencies(timeout_sec: int = 900) -> tuple[bool, str]:
    """Install Blackbird's pinned Python dependencies on first use."""
    requirements = os.path.join(_ROOT, "tools", "blackbird", "requirements.txt")
    if not os.path.isfile(requirements):
        return False, "Не найден tools/blackbird/requirements.txt."
    try:
        # Check only the modules Blackbird actually imports. A global
        # `pip check` can report unrelated panel conflicts and trigger
        # unnecessary upgrades/downgrades of shared dependencies.
        import importlib.metadata
        missing = []
        with open(requirements, encoding="utf-8") as stream:
            for line in stream:
                requirement = line.strip()
                if not requirement or requirement.startswith("#") or requirement.startswith("-"):
                    continue
                package = re.split(r"[<>=!~;\[]", requirement, maxsplit=1)[0].strip()
                if not package:
                    continue
                try:
                    importlib.metadata.version(package)
                except importlib.metadata.PackageNotFoundError:
                    missing.append(package)
        if not missing:
            return True, ""
        install = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", requirements],
            cwd=os.path.join(_ROOT, "tools", "blackbird"),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout_sec,
        )
        if install.returncode != 0:
            return False, (install.stderr or install.stdout or "Установка зависимостей Blackbird завершилась с ошибкой")[-5000:]
        return True, ""
    except subprocess.TimeoutExpired:
        return False, "Установка зависимостей Blackbird превысила допустимое время ожидания."
    except Exception as exc:
        return False, str(exc)


def _run_blackbird(username: str, timeout_sec: int = 300) -> tuple[str, str, int]:
    username = (username or "").strip()
    if not username or " " in username:
        return "", "Укажите одно имя пользователя без пробелов.", -1

    tool_dir = os.path.join(_ROOT, "tools", "blackbird")
    script = os.path.join(tool_dir, "blackbird.py")
    if not os.path.isfile(script):
        return "", "Blackbird не найден. Ожидается tools/blackbird/blackbird.py", -1

    ready, install_error = _ensure_blackbird_dependencies()
    if not ready:
        return "", "Не удалось автоматически установить зависимости Blackbird:\n" + install_error, -1

    cmd = [sys.executable, script, "--username", username, "--no-update", "--timeout", "15", "--max-concurrent-requests", "25"]
    try:
        py_path_parts = [tool_dir, os.path.join(tool_dir, "src"), os.path.join(tool_dir, "src", "modules")]
        py_path = os.pathsep.join(py_path_parts)
        proc = subprocess.run(
            cmd, cwd=tool_dir, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout_sec,
            env={**os.environ, "PYTHONPATH": py_path},
        )
        out = _strip_ansi(proc.stdout or "").strip()
        err = _strip_ansi(proc.stderr or "").strip()
        return out, err, proc.returncode
    except subprocess.TimeoutExpired:
        return "", "Превышено время ожидания ({} сек).".format(timeout_sec), -1
    except Exception as exc:
        return "", str(exc), -1


class ToolBlackbird(ToolBase):
    @property
    def tool_id(self) -> str:
        return "blackbird"

    @property
    def name(self) -> str:
        return "Blackbird"

    @property
    def description(self) -> str:
        return "Поиск аккаунтов по имени пользователя на 600+ платформах (WhatsMyName, p1ngul1n0)."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        username = (params.get("username") or "").strip()
        if username.startswith("@"):
            username = username[1:]
        if not re.fullmatch(r"[A-Za-z0-9_.-]{2,64}", username):
            return {"success": False, "error": "Username должен содержать 2–64 символа: латинские буквы, цифры, точку, дефис или подчёркивание."}

        try:
            timeout = max(60, min(600, int(params.get("timeout", 300) or 300)))
        except (TypeError, ValueError):
            timeout = 300
        out, err, code = _run_blackbird(username, timeout_sec=timeout)
        combined = (out + "\n" + err).strip()
        return {
            "success": code == 0,
            "output": combined or err or "Blackbird завершился без вывода.",
            "error": err if code != 0 else "",
        }
