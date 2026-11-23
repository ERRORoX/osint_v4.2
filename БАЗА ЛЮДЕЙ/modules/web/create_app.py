"""Создаёт Flask-приложение PeopleDB."""
from __future__ import annotations
import os
from flask import Flask
import config
from modules.db.init_db import init_db
from modules.web.register_routes import register_routes

def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(config.BASE_DIR, "templates"),
        static_folder=os.path.join(config.BASE_DIR, "static"),
    )
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
    app.config["JSON_AS_ASCII"] = False
    init_db()
    register_routes(app)
    return app
