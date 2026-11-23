"""Аналитика по контактам."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def get_analytics() -> dict:
    with get_connection() as conn:
        # Статистика по странам
        countries = conn.execute(
            "SELECT country, COUNT(*) as count FROM people WHERE country IS NOT NULL GROUP BY country ORDER BY count DESC"
        ).fetchall()

        # Статистика по операторам
        operators = conn.execute(
            "SELECT operator, COUNT(*) as count FROM people WHERE operator IS NOT NULL GROUP BY operator ORDER BY count DESC"
        ).fetchall()

        # Статистика по возрастам
        ages = conn.execute(
            "SELECT age, COUNT(*) as count FROM people WHERE age IS NOT NULL GROUP BY age ORDER BY age"
        ).fetchall()

        # Статистика по тегам
        tags = conn.execute(
            """SELECT t.name, t.color, COUNT(pt.person_id) as count
               FROM tags t
               LEFT JOIN person_tags pt ON t.id = pt.tag_id
               GROUP BY t.id
               ORDER BY count DESC"""
        ).fetchall()

        # Активность по датам
        activity = conn.execute(
            """SELECT DATE(created_at) as date, COUNT(*) as count
               FROM people
               WHERE created_at IS NOT NULL
               GROUP BY DATE(created_at)
               ORDER BY date DESC
               LIMIT 30"""
        ).fetchall()

        return {
            "countries": [dict(r) for r in countries],
            "operators": [dict(r) for r in operators],
            "ages": [dict(r) for r in ages],
            "tags": [dict(r) for r in tags],
            "activity": [dict(r) for r in activity],
        }
