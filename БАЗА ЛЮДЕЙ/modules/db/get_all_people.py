"""Список контактов с поиском по всей карточке, сортировкой и фильтром по тегу."""
from __future__ import annotations
from typing import Any, Optional
from modules.db.get_connection import get_connection
from modules.db.get_person_tags import get_person_tags

def get_all_people(search: str = "", sort: str = "updated", tag_id: Optional[int] = None, favorite_only: bool = False) -> list[dict]:
    with get_connection() as conn:
        query = """
            SELECT p.*,
                   COUNT(DISTINCT r.id) AS record_count,
                   COUNT(DISTINCT m.id) AS media_count
            FROM people p
            LEFT JOIN records r ON r.person_id = p.id
            LEFT JOIN media m ON m.person_id = p.id
        """
        params: list[Any] = []
        where: list[str] = []
        if tag_id:
            query += " INNER JOIN person_tags pt ON pt.person_id = p.id AND pt.tag_id = ?"
            params.append(tag_id)
        if favorite_only:
            where.append("p.is_favorite = 1")
        if search:
            like = f"%{search}%"
            where.append(
                """(
                    p.name LIKE ? OR p.phone LIKE ? OR p.notes LIKE ? OR p.email LIKE ?
                    OR IFNULL(p.operator,'') LIKE ? OR IFNULL(p.country,'') LIKE ?
                    OR IFNULL(p.city,'') LIKE ? OR IFNULL(p.address,'') LIKE ?
                    OR EXISTS (SELECT 1 FROM extra_phones ep WHERE ep.person_id = p.id AND ep.phone LIKE ?)
                    OR EXISTS (SELECT 1 FROM aliases al WHERE al.person_id = p.id AND al.alias LIKE ?)
                    OR EXISTS (SELECT 1 FROM social_profiles sp WHERE sp.person_id = p.id
                               AND (IFNULL(sp.title,'') LIKE ? OR IFNULL(sp.url,'') LIKE ? OR IFNULL(sp.extra,'') LIKE ?))
                    OR EXISTS (SELECT 1 FROM records rec WHERE rec.person_id = p.id AND IFNULL(rec.text,'') LIKE ?)
                )"""
            )
            params.extend([like] * 14)
        if where:
            query += " WHERE " + " AND ".join(where)
        query += " GROUP BY p.id"
        sort_map = {
            "name": "p.name COLLATE NOCASE ASC",
            "phone": "p.phone ASC",
            "records": "record_count DESC",
            "updated": "p.updated_at DESC",
            "created": "p.created_at DESC",
        }
        query += f" ORDER BY {sort_map.get(sort, sort_map['updated'])}"
        people = [dict(r) for r in conn.execute(query, params).fetchall()]
        for p in people:
            p["tags"] = get_person_tags(p["id"], conn)
        return people
