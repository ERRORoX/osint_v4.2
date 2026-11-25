"""Список профилей, где сохранено только имя и нет других данных."""
from __future__ import annotations

from flask import jsonify
from modules.db.get_connection import get_connection


def api_incomplete_people():
    try:
        with get_connection() as conn:
            rows = conn.execute("""
                SELECT p.id, p.name, p.created_at, p.updated_at
                FROM people p
                WHERE TRIM(COALESCE(p.name, '')) <> ''
                  AND TRIM(COALESCE(p.phone, '')) = ''
                  AND TRIM(COALESCE(p.email, '')) = ''
                  AND TRIM(COALESCE(p.notes, '')) = ''
                  AND TRIM(COALESCE(p.operator, '')) = ''
                  AND TRIM(COALESCE(p.country, '')) = ''
                  AND TRIM(COALESCE(p.birth_date, '')) = ''
                  AND TRIM(COALESCE(p.city, '')) = ''
                  AND TRIM(COALESCE(p.address, '')) = ''
                  AND TRIM(COALESCE(p.region, '')) = ''
                  AND TRIM(COALESCE(p.max, '')) = ''
                  AND TRIM(COALESCE(p.bank, '')) = ''
                  AND TRIM(COALESCE(p.avatar, '')) = ''
                  AND NOT EXISTS (SELECT 1 FROM records r WHERE r.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM media m WHERE m.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM social_profiles s WHERE s.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM aliases a WHERE a.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM extra_phones ep WHERE ep.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM person_relationships pr WHERE pr.person_id = p.id OR pr.related_person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM reminders rm WHERE rm.person_id = p.id)
                  AND NOT EXISTS (SELECT 1 FROM person_tags pt WHERE pt.person_id = p.id)
                ORDER BY lower(p.name), p.id
            """).fetchall()
            return jsonify([dict(row) for row in rows])
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
