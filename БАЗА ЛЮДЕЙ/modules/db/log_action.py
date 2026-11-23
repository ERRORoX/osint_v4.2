"""Логирование действий в audit_log."""
from __future__ import annotations

import json
from modules.db.get_connection import get_connection


def log_action(
    action: str,
    entity_type: str,
    entity_id: int = None,
    old_value: dict = None,
    new_value: dict = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO audit_log (action, entity_type, entity_id, old_value, new_value)
               VALUES (?, ?, ?, ?, ?)""",
            (
                action,
                entity_type,
                entity_id,
                json.dumps(old_value) if old_value else None,
                json.dumps(new_value) if new_value else None,
            ),
        )
