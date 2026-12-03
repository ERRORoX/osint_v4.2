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
    """Start Serveo; retry SSH on port 443 if port 22 is blocked."""
    ssh = shutil.which("ssh")
    if not ssh:
        print(
            "\nПубличный режим не запущен: SSH-клиент не найден. "
            "Установите его: sudo apt install openssh-client\n",
            flush=True,
        )
        return None

    print("Serveo Tunnel запускается через SSH (порт 22); если он недоступен, будет проверен порт 443...", flush=True)

    def launch(ssh_port):
        command = _serveo_command(port, ssh_port)
        print("Serveo: подключение к serveo.net через SSH-порт {}...".format(ssh_port), flush=True)
        try:
            proc = subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
            )
        except OSError as exc:
            print("Serveo: не удалось запустить SSH: {}".format(exc), flush=True)
            return None
        _TUNNEL_PROCESSES.append(proc)
        url_announced = False
        try:
            for raw_line in proc.stdout:
                line = raw_line.rstrip()
                if not line:
                    continue
                match = re.search(
                    r"https?://[a-zA-Z0-9.-]+\\.(?:serveo\\.net|serveousercontent\\.com)",
                    line, re.IGNORECASE,
                )
                if match and not url_announced:
                    url = match.group(0).rstrip(".,;)")
                    print("\nПУБЛИЧНАЯ ССЫЛКА: {}".format(url), flush=True)
                    print("Serveo может показывать посетителям промежуточную страницу-предупреждение.", flush=True)
                    print("Проверяйте ссылку с устройства/сети вне локального компьютера.", flush=True)
                    url_announced = True
                print("Serveo: {}".format(line), flush=True)
        except (OSError, ValueError) as exc:
            print("Serveo: ошибка чтения журнала: {}".format(exc), flush=True)
        code = proc.wait()
        if code != 0:
            print("Serveo: SSH-подключение через порт {} завершилось с кодом {}.".format(ssh_port, code), flush=True)
        elif not url_announced:
            print("Serveo: соединение завершилось до получения публичной ссылки.", flush=True)
        return code

    def supervise():
        code = launch(22)
        if code not in (None, 0):
            print("Serveo: пробую SSH over HTTPS на порту 443...", flush=True)
            code = launch(443)
        if code not in (None, 0):
            print(
                "Serveo не смог создать туннель ни через порт 22, ни через 443. "
                "Проверьте доступность serveo.net из этой сети.",
                flush=True,
            )

    # Запускаем первый SSH-процесс сразу, чтобы его можно было корректно завершить вместе с приложением.
    first = subprocess.Popen(
        _serveo_command(port, 22), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", bufsize=1,
    )
    _TUNNEL_PROCESSES.append(first)

    def relay_and_retry():
        def consume(proc, ssh_port):
            url_announced = False
            try:
                for raw_line in proc.stdout:
                    line = raw_line.rstrip()
                    if not line:
                        continue
                    match = re.search(
                        r"https?://[a-zA-Z0-9.-]+\\.(?:serveo\\.net|serveousercontent\\.com)",
                        line, re.IGNORECASE,
                    )
                    if match and not url_announced:
                        print("\nПУБЛИЧНАЯ ССЫЛКА: {}".format(match.group(0).rstrip(".,;)")), flush=True)
                        print("Serveo может показывать посетителям промежуточную страницу-предупреждение.", flush=True)
                        print("Проверяйте ссылку с устройства/сети вне локального компьютера.", flush=True)
                        url_announced = True
                    print("Serveo: {}".format(line), flush=True)
            except (OSError, ValueError) as exc:
                print("Serveo: ошибка чтения журнала: {}".format(exc), flush=True)
            return proc.wait(), url_announced

        code, announced = consume(first, 22)
        if code == 0 and announced:
            return
        print("Serveo: порт 22 не создал рабочую ссылку; проверяю порт 443...", flush=True)
        second = subprocess.Popen(
            _serveo_command(port, 443), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
        )
        _TUNNEL_PROCESSES.append(second)
        code, announced = consume(second, 443)
        if code != 0 or not announced:
            print("Serveo недоступен через порты 22 и 443. Публичный туннель не создан.", flush=True)

    threading.Thread(target=relay_and_retry, daemon=True).start()
    return first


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

    # По умолчанию пробуем включить публичный Quick Tunnel. Для локального режима: --local.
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
