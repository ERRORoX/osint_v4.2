#!/usr/bin/env python3
"""
PeopleDB — точка входа.

Запуск:
    python3 run.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    from modules.startup.ensure_packages import ensure_packages
    from modules.startup.parse_args import parse_args
    from modules.startup.open_browser import open_browser
    from modules.startup.print_banner import print_banner
    from modules.startup.start_server import start_server
    from modules.startup.auto_backup_thread import start_auto_backup_thread
    from modules.db.init_db import init_db
    from modules.web.create_app import create_app

    ensure_packages()
    args = parse_args()
    init_db()
    app = create_app()

    # Запуск авто-бэкапа
    start_auto_backup_thread()

    host_show = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    url = f"http://{host_show}:{args.port}"
    print_banner(url)

    if not args.no_browser:
        open_browser(url)

    start_server(app, args.host, args.port, args.debug)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n[PeopleDB] Остановлено.")
        raise SystemExit(0)
