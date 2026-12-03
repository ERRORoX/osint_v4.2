"""Runtime control for optional Serveo/Pinggy SSH reverse tunnels."""
import re
import shutil
import subprocess
import threading
import time

_LOCK = threading.RLock()
_STATE = {"enabled": False, "status": "disabled", "provider": None, "url": None, "message": "Туннель выключен"}
_PROCESS = None
_GENERATION = 0


def _providers(port):
    ssh = shutil.which("ssh")
    if not ssh:
        return []
    common = ["-o", "StrictHostKeyChecking=accept-new", "-o", "ExitOnForwardFailure=yes",
              "-o", "ConnectTimeout=12", "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3"]
    return [
        {"name": "Serveo", "port": 22, "host": "serveo.net",
         "cmd": [ssh, "-T", "-p", "22", *common, "-R", f"80:127.0.0.1:{port}", "serveo.net"],
         "pattern": r"https?://[a-zA-Z0-9.-]+\\.(?:serveo\\.net|serveousercontent\\.com)"},
        {"name": "Serveo", "port": 443, "host": "serveo.net",
         "cmd": [ssh, "-T", "-p", "443", *common, "-R", f"80:127.0.0.1:{port}", "serveo.net"],
         "pattern": r"https?://[a-zA-Z0-9.-]+\\.(?:serveo\\.net|serveousercontent\\.com)"},
        {"name": "Pinggy", "port": 443, "host": "free.pinggy.io",
         "cmd": [ssh, "-p", "443", *common, "-R", f"0:127.0.0.1:{port}", "free.pinggy.io"],
         "pattern": r"https?://[a-zA-Z0-9.-]+\\.(?:pinggy\\.link|pinggy-free\\.link)"},
    ]


def status():
    with _LOCK:
        return dict(_STATE)


def _set(generation, **values):
    with _LOCK:
        if generation != _GENERATION:
            return False
        _STATE.update(values)
        return True


def enable(port=5000):
    global _GENERATION
    with _LOCK:
        if _STATE.get("enabled") and _STATE.get("status") in ("starting", "connected"):
            return dict(_STATE)
        _GENERATION += 1
        generation = _GENERATION
        _STATE.update({"enabled": True, "status": "starting", "provider": None, "url": None,
                       "message": "Подключаем Serveo, затем Pinggy..."})
    threading.Thread(target=_supervise, args=(generation, int(port)), daemon=True).start()
    return status()


def _supervise(generation, port):
    global _PROCESS
    providers = _providers(port)
    if not providers:
        _set(generation, enabled=False, status="error", message="SSH-клиент не найден. Установите openssh-client.")
        return
    for provider in providers:
        with _LOCK:
            if generation != _GENERATION or not _STATE["enabled"]:
                return
            _STATE.update({"status": "starting", "provider": provider["name"],
                           "message": f'{provider["name"]}: подключение через SSH/{provider["port"]}...'})
        try:
            proc = subprocess.Popen(provider["cmd"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace", bufsize=1)
        except OSError as exc:
            _set(generation, message=f"Не удалось запустить SSH: {exc}")
            continue
        with _LOCK:
            if generation != _GENERATION or not _STATE["enabled"]:
                proc.terminate()
                return
            _PROCESS = proc
        announced = False
        try:
            while True:
                line = proc.stdout.readline()
                if not line:
                    break
                match = re.search(provider["pattern"], line, re.IGNORECASE)
                if match and not announced:
                    url = match.group(0).rstrip(".,;)")
                    announced = True
                    _set(generation, status="connected", provider=provider["name"], url=url,
                         message="Публичный туннель активен.")
                if generation != _GENERATION:
                    break
        except Exception as exc:
            _set(generation, message=f"Ошибка чтения SSH: {exc}")
        code = proc.poll()
        if code is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                proc.kill()
        with _LOCK:
            if _PROCESS is proc:
                _PROCESS = None
            if generation != _GENERATION or not _STATE["enabled"]:
                return
        if announced:
            _set(generation, status="error", enabled=False, url=None,
                 message="Туннель отключился. Включите его повторно.")
        else:
            _set(generation, status="starting", url=None,
                 message=f'{provider["name"]} не подключился; пробуем следующий способ...')
    _set(generation, status="error", enabled=False, provider=None, url=None,
         message="Не удалось создать туннель через Serveo и Pinggy. Проверьте VPN/сеть.")


def disable():
    global _GENERATION, _PROCESS
    with _LOCK:
        _GENERATION += 1
        proc = _PROCESS
        _PROCESS = None
        _STATE.update({"enabled": False, "status": "disabled", "provider": None, "url": None,
                       "message": "Туннель выключен."})
    if proc is not None and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=4)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    return status()
