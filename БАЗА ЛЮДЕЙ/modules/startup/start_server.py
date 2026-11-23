"""Запускает веб-сервер (waitress или Flask)."""
from __future__ import annotations

import socket
import sys


def _port_in_use(host: str, port: int) -> bool:
    check_host = "127.0.0.1" if host in ("0.0.0.0", "") else host
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((check_host, port)) == 0


def start_server(app, host: str, port: int, debug: bool = False) -> None:
    if _port_in_use(host, port):
        print(f"[PeopleDB] Ошибка: порт {port} уже занят.")
        print(f"  Остановите старый процесс:")
        print(f"    fuser -k {port}/tcp")
        print(f"  Или запустите на другом порту:")
        print(f"    python3 run.py --port 5001")
        sys.exit(1)

    try:
        from waitress import serve

        if not debug:
            serve(app, host=host, port=port, threads=8)
            return
    except OSError as e:
        if getattr(e, "errno", None) == 98:
            print(f"[PeopleDB] Порт {port} занят. Команда: fuser -k {port}/tcp")
            sys.exit(1)
        raise
    except ImportError:
        pass

    try:
        app.run(host=host, port=port, debug=debug, use_reloader=False)
    except OSError as e:
        if getattr(e, "errno", None) == 98:
            print(f"[PeopleDB] Порт {port} занят. Команда: fuser -k {port}/tcp")
            sys.exit(1)
        raise
