"""Получает историю изменений."""
from __future__ import annotations

from typing import Optional
from modules.db.get_connection import get_connection


def get_audit_log(entity_type: str = None, entity_id: int = None, limit: int = 100) -> list[dict]:
    with get_connection() as conn:
        query = "SELECT * FROM audit_log"
        params = []
        conditions = []

        if entity_type:
            conditions.append("entity_type = ?")
            params.append(entity_type)

        if entity_id:
            conditions.append("entity_id = ?")
            params.append(entity_id)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        logs = conn.execute(query, params).fetchall()
        return [dict(r) for r in logs]
