"""Страница с графом связей между контактами."""
from __future__ import annotations

from flask import render_template
import config


def page_graph():
    return render_template(
        "graph.html",
        app_name=config.APP_NAME,
        app_version=config.APP_VERSION,
    )
