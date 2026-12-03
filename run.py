#!/usr/bin/env python3
"""
Главный файл запуска OSINT Panel.
Обычный запуск: python3 run.py
Публичный временный доступ: python3 run.py --public
Публичный режим использует Serveo SSH reverse tunnel без встроенной авторизации.
"""
import os
import re
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)


def ensure_deps():
    """Проверяет базовые зависимости; устанавливает requirements только при их отсутствии."""
    try:
        import flask  # noqa: F401
        import flask_cors  # noqa: F401
        import pydantic_settings  # noqa: F401
        import astral  # noqa: F401
        import numpy  # noqa: F401
        import scipy  # noqa: F401
        import reverse_geocoder  # noqa: F401
        import flask_limiter  # noqa: F401
        import cv2  # noqa: F401
    except ImportError:
        print("Устанавливаю зависимости проекта...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])


_TUNNEL_PROCESSES = []


def _serveo_command(port, ssh_port):
    return [
        shutil.which("ssh") or "ssh",
        "-T",
        "-p", str(ssh_port),
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "ConnectTimeout=12",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=3",
        "-R", "80:127.0.0.1:{}".format(port),
        "serveo.net",
    ]


def start_public_tunnel(port):
    """Try Serveo first, then Pinggy over SSH/443."""
    ssh = shutil.which("ssh")
    if not ssh:
        print(
            "\nПубличный режим не запущен: SSH-клиент не найден. "
            "Установите его: sudo apt install openssh-client\n",
            flush=True,
        )
        return None

    providers = [
        {
            "name": "Serveo",
            "port": 22,
            "command": [
                ssh, "-T", "-p", "22",
                "-o", "StrictHostKeyChecking=accept-new",
                "-o", "ExitOnForwardFailure=yes",
                "-o", "ConnectTimeout=12",
                "-o", "ServerAliveInterval=30",
                "-o", "ServerAliveCountMax=3",
                "-R", "80:127.0.0.1:{}".format(port), "serveo.net",
            ],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:serveo\.net|serveousercontent\.com)",
        },
        {
            "name": "Serveo",
            "port": 443,
            "command": [
                ssh, "-T", "-p", "443",
                "-o", "StrictHostKeyChecking=accept-new",
                "-o", "ExitOnForwardFailure=yes",
                "-o", "ConnectTimeout=12",
                "-o", "ServerAliveInterval=30",
                "-o", "ServerAliveCountMax=3",
                "-R", "80:127.0.0.1:{}".format(port), "serveo.net",
            ],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:serveo\.net|serveousercontent\.com)",
        },
        {
            "name": "Pinggy",
            "port": 443,
            "command": [
                ssh, "-p", "443",
                "-o", "StrictHostKeyChecking=accept-new",
                "-o", "ExitOnForwardFailure=yes",
                "-o", "ConnectTimeout=15",
                "-o", "ServerAliveInterval=30",
                "-o", "ServerAliveCountMax=3",
                "-R", "0:127.0.0.1:{}".format(port), "free.pinggy.io",
            ],
            "pattern": r"https?://[a-zA-Z0-9.-]+\.(?:pinggy\.link|pinggy-free\.link)",
        },
    ]

    print("Публичный туннель: проверяю Serveo, затем Pinggy через SSH/443...", flush=True)

    def relay_provider(provider):
        name = provider["name"]
        port_num = provider["port"]
        print("{}: подключение через SSH-порт {}...".format(name, port_num), flush=True)
        try:
            proc = subprocess.Popen(
                provider["command"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
            )
        except OSError as exc:
            print("{}: не удалось запустить SSH: {}".format(name, exc), flush=True)
            return None, False

        _TUNNEL_PROCESSES.append(proc)
        announced = False
        try:
            for raw_line in proc.stdout:
                line = raw_line.rstrip()
                if not line:
                    continue
                match = re.search(provider["pattern"], line, re.IGNORECASE)
                if match and not announced:
                    url = match.group(0).rstrip(".,;)")
                    print("\nПУБЛИЧНАЯ ССЫЛКА: {}".format(url), flush=True)
                    print("Проверяйте ссылку с другого устройства или через мобильную сеть.", flush=True)
                    announced = True
                print("{}: {}".format(name, line), flush=True)
        except (OSError, ValueError) as exc:
            print("{}: ошибка чтения журнала: {}".format(name, exc), flush=True)
        code = proc.wait()
        if code != 0:
            print("{}: SSH-подключение через порт {} завершилось с кодом {}.".format(name, port_num, code), flush=True)
        return code, announced

    def supervise():
        for provider in providers:
            code, announced = relay_provider(provider)
            if code == 0 and announced:
                return
            if provider is not providers[-1]:
                print("Туннель не создан; переключаюсь на следующий способ...", flush=True)
        print(
            "Не удалось создать публичный туннель через Serveo и Pinggy. "
            "Локальная панель продолжает работать; проверьте ограничения сети или используйте VPS.",
            flush=True,
        )

    # Return a lightweight process-like sentinel to preserve the existing main() lifecycle.
    sentinel = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(10**8)"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    _TUNNEL_PROCESSES.append(sentinel)
    threading.Thread(target=supervise, daemon=True).start()
    return sentinel


def run_worker():
    sys.path.insert(0, os.path.join(ROOT, "backend"))
    from app import app

    port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
    print("OSINT Panel + GeoHunter: http://127.0.0.1:{}".format(port))
    app.run(host="127.0.0.1", port=port, threaded=True, debug=False, use_reloader=False)


def main():
    ensure_deps()
    if "--worker" in sys.argv:
        run_worker()
        return

    # По умолчанию пробуем включить публичный Serveo SSH-туннель. Для локального режима: --local.
    public_mode = "--local" not in sys.argv and os.environ.get("OSINT_PUBLIC_MODE", "1").lower() not in ("0", "false", "no")
    port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
    tunnel = None

    if public_mode:
        if not shutil.which("ssh"):
            print(
                "cloudflared не найден — запускаю только локально. "
                "Установите cloudflared, чтобы run.py автоматически создавал публичную ссылку.\n"
            )
            public_mode = False

    if public_mode:
        os.environ.pop("OSINT_PUBLIC_ACCESS_PASSWORD", None)
        print("\nПубличный доступ включён без авторизации.")
        print("ВНИМАНИЕ: любой обладатель публичной ссылки получает доступ к панели и общей базе данных.\n")
        tunnel = start_public_tunnel(port)
        if tunnel is None:
            return

    worker = None
    try:
        # Supervisor перезапускает Flask после обновления; туннель остаётся активным.
        while True:
            worker = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker"])
            code = worker.wait()
            if code != 75:
                if code:
                    print("Сервер завершился с кодом {}.".format(code))
                break
            print("Обновление установлено. Перезапускаю OSINT Panel...")
            time.sleep(0.8)
    except KeyboardInterrupt:
        print("\nОстановка OSINT Panel...", flush=True)
        if worker is not None and worker.poll() is None:
            worker.terminate()
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
    finally:
        for tunnel_process in _TUNNEL_PROCESSES:
            if tunnel_process.poll() is None:
                tunnel_process.terminate()
                try:
                    tunnel_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    tunnel_process.kill()


if __name__ == "__main__":
    main()
