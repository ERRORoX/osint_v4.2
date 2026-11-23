"""API: управление напоминаниями."""
from __future__ import annotations

from flask import jsonify, request
from modules.db.add_reminder import add_reminder
from modules.db.delete_reminder import delete_reminder
from modules.db.get_reminders import get_reminders
from modules.db.update_reminder import update_reminder


def api_reminders_list():
    person_id = request.args.get("person_id")
    upcoming = request.args.get("upcoming", "").lower() in ("1", "true", "yes")
    person_id = int(person_id) if person_id and str(person_id).isdigit() else None

    try:
        reminders = get_reminders(person_id, upcoming)
        return jsonify(reminders)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_reminders_add(person_id: int):
    body = request.json or {}
    reminder_type = body.get("reminder_type", "custom")
    reminder_date = body.get("reminder_date")
    reminder_time = body.get("reminder_time")
    title = body.get("title")
    notes = body.get("notes")

    try:
        reminder_id = add_reminder(person_id, reminder_type, reminder_date, reminder_time, title, notes)
        return jsonify({"ok": True, "id": reminder_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_reminders_update(reminder_id: int):
    body = request.json or {}
    try:
        update_reminder(
            reminder_id,
            is_completed=body.get("is_completed"),
            reminder_date=body.get("reminder_date"),
            reminder_time=body.get("reminder_time"),
            title=body.get("title"),
            notes=body.get("notes"),
        )
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


def api_reminders_delete(reminder_id: int):
    try:
        delete_reminder(reminder_id)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
