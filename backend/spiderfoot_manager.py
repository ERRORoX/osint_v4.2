"""Lifecycle manager for the bundled SpiderFoot web UI.

SpiderFoot is kept as a separate process and bound to loopback only.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPIDERFOOT_ROOT = PROJECT_ROOT / "spiderfoot"
HOST = "127.0.0.1"
PORT = 5001
URL = f"http://{HOST}:{PORT}/"
_LOG_PATH = PROJECT_ROOT / "data" / "spiderfoot.log"
_LOCK = threading.RLock()
_PROCESS: subprocess.Popen | None = None
_LOG_HANDLE = None


def _python_executable() -> str:
    configured = os.environ.get("SPIDERFOOT_PYTHON", "").strip()
    if configured:
        return configured
    candidates = (
        SPIDERFOOT_ROOT / ".venv" / "bin" / "python",
        SPIDERFOOT_ROOT / ".venv" / "Scripts" / "python.exe",
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def _port_is_open() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.35):
            return True
    except OSError:
        return False


def _dependencies_ready(python: str) -> tuple[bool, str]:
    try:
        check = subprocess.run(
            [python, "-c", "import cherrypy, cherrypy_cors"],
            cwd=str(SPIDERFOOT_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    if check.returncode:
        detail = (check.stderr or check.stdout or "SpiderFoot dependencies are missing").strip()
        return False, detail[-1200:]
    return True, ""


def get_spiderfoot_status() -> dict[str, Any]:
    global _PROCESS, _LOG_HANDLE
    with _LOCK:
        managed = _PROCESS is not None and _PROCESS.poll() is None
        if _PROCESS is not None and not managed:
            _PROCESS = None
            if _LOG_HANDLE:
                _LOG_HANDLE.close()
                _LOG_HANDLE = None
        available = _port_is_open()
        return {
            "success": True,
            "running": bool(managed or available),
            "managed": bool(managed),
            "pid": _PROCESS.pid if managed else None,
            "url": URL,
            "host": HOST,
            "port": PORT,
            "log_path": str(_LOG_PATH.relative_to(PROJECT_ROOT)),
        }


def start_spiderfoot() -> dict[str, Any]:
    global _PROCESS, _LOG_HANDLE
    with _LOCK:
        current = get_spiderfoot_status()
        if current["running"]:
            return {"success": True, "already_running": True, **current}

        entry = SPIDERFOOT_ROOT / "sf.py"
        if not entry.is_file():
            return {"success": False, "error": "Не найден spiderfoot/sf.py."}

        python = _python_executable()
        ready, detail = _dependencies_ready(python)
        if not ready:
            return {
                "success": False,
                "setup_required": True,
                "error": "Не найдены зависимости SpiderFoot в выбранном Python.",
                "detail": detail,
                "setup_command": (
                    "python3 -m venv spiderfoot/.venv && "
                    "spiderfoot/.venv/bin/python -m pip install -r spiderfoot/requirements.txt"
                ),
            }

        if _port_is_open():
            return {
                "success": False,
                "error": f"Порт {PORT} уже занят другим процессом. Освободите его или остановите другой SpiderFoot.",
            }

        _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        _LOG_HANDLE = _LOG_PATH.open("a", encoding="utf-8")
        try:
            _PROCESS = subprocess.Popen(
                [python, str(entry), "-l", f"{HOST}:{PORT}"],
                cwd=str(SPIDERFOOT_ROOT),
                stdin=subprocess.DEVNULL,
                stdout=_LOG_HANDLE,
                stderr=subprocess.STDOUT,
                close_fds=True,
                start_new_session=(os.name != "nt"),
            )
        except OSError as exc:
            _LOG_HANDLE.close()
            _LOG_HANDLE = None
            _PROCESS = None
            return {"success": False, "error": f"Не удалось запустить SpiderFoot: {exc}"}

        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if _PROCESS.poll() is not None:
                code = _PROCESS.returncode
                _PROCESS = None
                _LOG_HANDLE.flush()
                _LOG_HANDLE.close()
                _LOG_HANDLE = None
                return {
                    "success": False,
                    "error": f"SpiderFoot завершился при запуске (код {code}).",
                    "log_path": str(_LOG_PATH.relative_to(PROJECT_ROOT)),
                }
            if _port_is_open():
                return {"success": True, **get_spiderfoot_status()}
            time.sleep(0.25)

        try:
            _PROCESS.terminate()
            _PROCESS.wait(timeout=4)
        except (OSError, subprocess.TimeoutExpired):
            try:
                _PROCESS.kill()
            except OSError:
                pass
        _PROCESS = None
        _LOG_HANDLE.close()
        _LOG_HANDLE = None
        return {
            "success": False,
            "error": "SpiderFoot не открыл веб-интерфейс за 20 секунд.",
            "log_path": str(_LOG_PATH.relative_to(PROJECT_ROOT)),
        }


def stop_spiderfoot() -> dict[str, Any]:
    global _PROCESS, _LOG_HANDLE
    with _LOCK:
        if _PROCESS is None or _PROCESS.poll() is not None:
            _PROCESS = None
            if _LOG_HANDLE:
                _LOG_HANDLE.close()
                _LOG_HANDLE = None
            if _port_is_open():
                return {
                    "success": False,
                    "error": "Порт SpiderFoot занят процессом, которым эта панель не управляет. Остановите его вручную.",
                }
            return {"success": True, "running": False, "message": "SpiderFoot уже остановлен."}

        try:
            _PROCESS.terminate()
            _PROCESS.wait(timeout=6)
        except subprocess.TimeoutExpired:
            _PROCESS.kill()
            _PROCESS.wait(timeout=3)
        except OSError as exc:
            return {"success": False, "error": f"Не удалось остановить SpiderFoot: {exc}"}
        _PROCESS = None
        if _LOG_HANDLE:
            _LOG_HANDLE.close()
            _LOG_HANDLE = None
        return {"success": True, "running": False, "message": "SpiderFoot остановлен."}
