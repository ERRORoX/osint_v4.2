"""Страница дашборда с аналитикой."""
from __future__ import annotations

from flask import render_template
import config


def page_dashboard():
    return render_template(
        "dashboard.html",
        app_name=config.APP_NAME,
        app_version=config.APP_VERSION,
    )
