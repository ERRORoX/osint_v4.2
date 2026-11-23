"""Главная страница: список контактов / импорт / теги."""
from __future__ import annotations
from flask import render_template
import config

def page_index():
    return render_template(
        "index.html",
        app_name=config.APP_NAME,
        app_version=config.APP_VERSION,
    )
