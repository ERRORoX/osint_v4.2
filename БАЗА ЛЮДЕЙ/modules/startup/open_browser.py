"""Открывает браузер с адресом программы."""
from __future__ import annotations
import threading
import time
import webbrowser

def open_browser(url: str, delay: float = 1.2) -> None:
    def _go():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass
    threading.Thread(target=_go, daemon=True).start()
