"""Страница карточки одного контакта."""
from __future__ import annotations
from flask import render_template
import config

def page_person(person_id: int):
    return render_template(
        "person.html",
        person_id=person_id,
        app_name=config.APP_NAME,
        app_version=config.APP_VERSION,
    )
