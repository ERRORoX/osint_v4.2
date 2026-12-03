"""Runtime control for optional Serveo/Pinggy SSH reverse tunnels.

The tunnel is opt-in. Once a tunnel has connected successfully, unexpected
disconnects are retried with bounded exponential backoff until the user
explicitly disables the tunnel or the application exits.
"""
import re
import shutil
import subprocess
import threading
import time

_LOCK = threading.RLock()
_STATE = {
    "enabled": False,
    "status": "disabled",
    "provider": None,
    "url": None,
    "message": "Туннель выключен",
}
_PROCESS = None
_GENERATION = 0


def _providers(port):
    ssh = shutil.which("ssh")
    if not ssh:
        return []
    common = [
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "ConnectTimeout=12",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=3",
    ]
    return [
        {
            "name": "Serveo",
            "port": 22,
            "cmd": [ssh, "-T", "-p", "22", *common, "-R", f"80:127.0.0.1:{port}", "serveo.net"],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:serveo\.net|serveousercontent\.com)",
        },
        {
            "name": "Serveo",
            "port": 443,
            "cmd": [ssh, "-T", "-p", "443", *common, "-R", f"80:127.0.0.1:{port}", "serveo.net"],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:serveo\.net|serveousercontent\.com)",
        },
        {
            "name": "Pinggy",
            "port": 443,
            "cmd": [ssh, "-p", "443", *common, "-R", f"0:127.0.0.1:{port}", "free.pinggy.io"],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:pinggy\.link|pinggy-free\.link)",
        },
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


def _still_enabled(generation):
    with _LOCK:
        return generation == _GENERATION and bool(_STATE.get("enabled"))


def _wait_for_retry(generation, seconds):
    for _ in range(max(0, int(seconds))):
        if not _still_enabled(generation):
            return False
        time.sleep(1)
    return _still_enabled(generation)


def enable(port=5000):
    global _GENERATION
    with _LOCK:
        if _STATE.get("enabled") and _STATE.get("status") in ("starting", "connected", "reconnecting"):
            return dict(_STATE)
        _GENERATION += 1
        generation = _GENERATION
        _STATE.update({
            "enabled": True,
            "status": "starting",
            "provider": None,
            "url": None,
            "message": "Подключаем Serveo, затем Pinggy...",
        })
    threading.Thread(target=_supervise, args=(generation, int(port)), daemon=True).start()
    return status()


def _stop_process(proc):
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=4)
    except Exception:
        try:
            proc.kill()
            proc.wait(timeout=2)
        except Exception:
            pass


def _supervise(generation, port):
    global _PROCESS
    providers = _providers(port)
    if not providers:
        _set(
            generation,
            enabled=False,
            status="error",
            message="SSH-клиент не найден. Установите openssh-client.",
        )
        return

    ever_connected = False
    reconnect_attempt = 0

    while _still_enabled(generation):
        connected_this_round = False

        for provider in providers:
            if not _still_enabled(generation):
                return

            _set(
                generation,
                status="starting" if not ever_connected else "reconnecting",
                provider=provider["name"],
                url=None,
                message=f'{provider["name"]}: подключение через SSH/{provider["port"]}...',
            )

            try:
                proc = subprocess.Popen(
                    provider["cmd"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                )
            except OSError as exc:
                _set(generation, message=f"Не удалось запустить SSH: {exc}")
                continue

            with _LOCK:
                if generation != _GENERATION or not _STATE["enabled"]:
                    _stop_process(proc)
                    return
                _PROCESS = proc

            announced = False
            try:
                while _still_enabled(generation):
                    line = proc.stdout.readline()
                    if not line:
                        break
                    match = re.search(provider["pattern"], line, re.IGNORECASE)
                    if match and not announced:
                        url = match.group(0).rstrip(".,;)")
                        announced = True
                        connected_this_round = True
                        ever_connected = True
                        reconnect_attempt = 0
                        _set(
                            generation,
                            status="connected",
                            provider=provider["name"],
                            url=url,
                            message="Публичный туннель активен.",
                        )
            except Exception as exc:
                _set(generation, message=f"Ошибка чтения SSH: {exc}")
            finally:
                _stop_process(proc)
                with _LOCK:
                    if _PROCESS is proc:
                        _PROCESS = None

            if not _still_enabled(generation):
                return

            if announced:
                # The SSH process exited after publishing a URL: treat this as
                # a dropped tunnel and restart provider discovery.
                reconnect_attempt += 1
                delay = min(60, 3 * (2 ** min(reconnect_attempt - 1, 5)))
                _set(
                    generation,
                    status="reconnecting",
                    provider=None,
                    url=None,
                    message=f"Туннель оборвался. Повторное подключение через {delay} сек.",
                )
                break

            _set(
                generation,
                status="reconnecting" if ever_connected else "starting",
                url=None,
                message=f'{provider["name"]} не подключился; проверяем следующий способ...',
            )

        if connected_this_round:
            # This round connected and then disconnected. Retry indefinitely,
            # but with a bounded delay so a flaky network cannot cause a loop.
            if not _wait_for_retry(generation, delay):
                return
            continue

        if ever_connected:
            # All providers failed after a previously successful session.
            reconnect_attempt += 1
            delay = min(60, 3 * (2 ** min(reconnect_attempt - 1, 5)))
            _set(
                generation,
                status="reconnecting",
                provider=None,
                url=None,
                message=f"Серверы туннеля недоступны. Новая попытка через {delay} сек.",
            )
            if not _wait_for_retry(generation, delay):
                return
            continue

        _set(
            generation,
            status="error",
            enabled=False,
            provider=None,
            url=None,
            message="Не удалось создать туннель через Serveo и Pinggy. Проверьте VPN/сеть.",
        )
        return


def disable():
    global _GENERATION, _PROCESS
    with _LOCK:
        _GENERATION += 1
        proc = _PROCESS
        _PROCESS = None
        _STATE.update({
            "enabled": False,
            "status": "disabled",
            "provider": None,
            "url": None,
            "message": "Туннель выключен.",
        })
    _stop_process(proc)
    return status()
