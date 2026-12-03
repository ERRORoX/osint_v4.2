#!/usr/bin/env python3
"""
Главный файл запуска OSINT Panel.
Обычный запуск: python3 run.py
Публичный временный доступ: python3 run.py --public
Публичный режим использует Cloudflare Quick Tunnel и общий пароль.
"""
import os
import re
import secrets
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


def start_public_tunnel(port):
    """Start a Quick Tunnel and relay its URL plus actionable diagnostics."""
    binary = shutil.which("cloudflared")
    if not binary:
        print(
            "\nПубличный режим не запущен: cloudflared не найден.\n"
            "Установите cloudflared и повторите запуск: python3 run.py\n"
            "Локальный режим: python3 run.py --local\n",
            flush=True,
        )
        return None

    # Let cloudflared choose QUIC/UDP or HTTP/2/TCP automatically.
    # Forcing HTTP/2 can break networks where TCP/7844 is blocked but UDP/7844 works.
    command = [
        binary, "tunnel", "--no-autoupdate",
        "--protocol", "auto",
        "--loglevel", "info",
        "--url", "http://127.0.0.1:{}".format(port),
    ]
    try:
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
        )
    except OSError as exc:
        print("Не удалось запустить Cloudflare Tunnel: {}".format(exc), flush=True)
        return None

    def relay_output():
        url_announced = False
        try:
            for raw_line in process.stdout:
                line = raw_line.rstrip()
                if not line:
                    continue
                # Only a generated hostname is a visitor URL. The API host
                # api.trycloudflare.com may appear in error messages and is NOT
                # the public address; never announce it as a working tunnel.
                match = re.search(
                    r"https://((?!api(?:\.|/))[a-zA-Z0-9-]+)\.trycloudflare\.com",
                    line,
                    re.IGNORECASE,
                )
                if match:
                    url = match.group(0).rstrip(".,;)")
                    if not url_announced:
                        print("\nПУБЛИЧНАЯ ССЫЛКА: {}".format(url), flush=True)
                        print("Проверяйте ссылку с устройства/сети вне локального компьютера.", flush=True)
                        url_announced = True
                # Always print the original log line, including API errors.
                print("Cloudflare: {}".format(line), flush=True)
        except (OSError, ValueError) as exc:
            print("Cloudflare: ошибка чтения журнала: {}".format(exc), flush=True)
        finally:
            code = process.poll()
            if code not in (None, 0):
                print(
                    "Cloudflare Tunnel завершился с кодом {}. "
                    "Публичная ссылка не работает; проверьте сообщения выше.".format(code),
                    flush=True,
                )
            elif not url_announced:
                print(
                    "Cloudflare Tunnel остановился до получения публичной ссылки. "
                    "Проверьте доступность сети Cloudflare и TCP-порта 7844.",
                    flush=True,
                )

    threading.Thread(target=relay_output, daemon=True).start()
    print(
        "Cloudflare Tunnel запускается; ожидаю подключения и временную ссылку...",
        flush=True,
    )
    return process


def run_worker():
    sys.path.insert(0, os.path.join(ROOT, "backend"))
    from app import app

    port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
    print("OSINT Panel + GeoHunter: http://127.0.0.1:{}".format(port))
    if os.environ.get("OSINT_PUBLIC_ACCESS_PASSWORD"):
        print("Публичный режим защищён общим паролем (пользователь: osint).")
    app.run(host="127.0.0.1", port=port, threaded=True, debug=False, use_reloader=False)


def main():
    ensure_deps()
    if "--worker" in sys.argv:
        run_worker()
        return

    # По умолчанию пробуем включить публичный Quick Tunnel. Для локального режима: --local.
    public_mode = "--local" not in sys.argv and os.environ.get("OSINT_PUBLIC_MODE", "1").lower() not in ("0", "false", "no")
    port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
    tunnel = None

    if public_mode:
        if not shutil.which("cloudflared"):
            print(
                "cloudflared не найден — запускаю только локально. "
                "Установите cloudflared, чтобы run.py автоматически создавал публичную ссылку.\n"
            )
            public_mode = False

    if public_mode:
        password = secrets.token_urlsafe(18)
        os.environ["OSINT_PUBLIC_ACCESS_PASSWORD"] = password
        print("\nПубличный доступ включён.")
        print("Пользователь: osint")
        print("Общий пароль: {}".format(password))
        print("Не публикуйте пароль в открытом доступе.\n")
        tunnel = start_public_tunnel(port)
        if tunnel is None:
            os.environ.pop("OSINT_PUBLIC_ACCESS_PASSWORD", None)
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
        if tunnel is not None and tunnel.poll() is None:
            tunnel.terminate()
            try:
                tunnel.wait(timeout=5)
            except subprocess.TimeoutExpired:
                tunnel.kill()


if __name__ == "__main__":
    main()
