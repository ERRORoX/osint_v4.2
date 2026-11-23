"""Читает аргументы командной строки: --host --port --no-browser."""
from __future__ import annotations
import argparse
import config

def parse_args():
    p = argparse.ArgumentParser(description="PeopleDB — база данных людей")
    p.add_argument("--host", default=config.HOST, help="Адрес сервера")
    p.add_argument("--port", type=int, default=config.PORT, help="Порт")
    p.add_argument("--no-browser", action="store_true", help="Не открывать браузер")
    p.add_argument("--debug", action="store_true", help="Режим отладки Flask")
    return p.parse_args()
