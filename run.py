#!/usr/bin/env python3
"""
Главный файл запуска OSINT Panel.
Обычный запуск: python3 run.py
Режим supervisor автоматически поднимает сервер повторно после установки обновления.
"""
import os
import subprocess
import sys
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


def run_worker():
    sys.path.insert(0, os.path.join(ROOT, "backend"))
    from app import app
    import importlib.util
    import sys as _sys
    from werkzeug.middleware.dispatcher import DispatcherMiddleware
    from werkzeug.serving import run_simple

    gh_root = os.path.join(ROOT, "tools", "geohunter")
    gh_backend = os.path.join(gh_root, "backend")
    gh_entry = os.path.join(gh_backend, "geohunter_blueprint.py")
    spec = importlib.util.spec_from_file_location(
        "osint_geohunter", gh_entry, submodule_search_locations=[gh_backend]
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Не удалось загрузить backend GeoHunter")
    gh_package = importlib.util.module_from_spec(spec)
    _sys.modules[spec.name] = gh_package
    spec.loader.exec_module(gh_package)

    application = DispatcherMiddleware(app, {"/geohunter": gh_package.app})
    port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
    print("Панель запущена: http://127.0.0.1:{}".format(port))
    print("GeoHunter доступен внутри панели: http://127.0.0.1:{}/geohunter/photo/".format(port))
    run_simple("127.0.0.1", port, application, threaded=True, use_reloader=False)


def main():
    ensure_deps()
    if "--worker" in sys.argv:
        run_worker()
        return

    # Supervisor остаётся запущенным, пока рабочий Flask-процесс перезапускается.
    while True:
        worker = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--worker"])
        code = worker.wait()
        if code != 75:
            if code:
                print("Сервер завершился с кодом {}.".format(code))
            break
        print("Обновление установлено. Перезапускаю OSINT Panel...")
        time.sleep(0.8)


if __name__ == "__main__":
    main()
