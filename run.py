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
    """Запускает временный Cloudflare Quick Tunnel к локальному Flask."""
    binary = shutil.which("cloudflared")
    if not binary:
        print(
            "\nПубличный режим не запущен: cloudflared не найден.\n"
            "Установите cloudflared для вашей ОС и повторите: python3 run.py --public\n"
            "Обычный локальный запуск остаётся доступен командой: python3 run.py\n"
        )
        return None

    command = [
        binary, "tunnel", "--no-autoupdate",
        "--url", "http://127.0.0.1:{}".format(port),
    ]
    try:
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1,
        )
    except OSError as exc:
        print("Не удалось запустить Cloudflare Tunnel: {}".format(exc))
        return None

    def relay_output():
        try:
            for line in process.stdout:
                line = line.rstrip()
                if not line:
                    continue
                match = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
                if match:
                    print("\nПУБЛИЧНАЯ ССЫЛКА: {}".format(match.group(0)), flush=True)
                elif "ERR" in line.upper() or "ERROR" in line.upper():
                    print("Cloudflare: {}".format(line), flush=True)
        except (OSError, ValueError):
            pass

    threading.Thread(target=relay_output, daemon=True).start()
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
    finally:
        if tunnel is not None and tunnel.poll() is None:
            tunnel.terminate()
            try:
                tunnel.wait(timeout=5)
            except subprocess.TimeoutExpired:
                tunnel.kill()


if __name__ == "__main__":
    main()
