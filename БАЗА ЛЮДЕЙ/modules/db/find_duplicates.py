"""Поиск дубликатов контактов."""
from __future__ import annotations

from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def find_duplicates() -> list[dict]:
    """Находит потенциальные дубликаты контактов."""
    duplicates = []

    with get_connection() as conn:
        # Дубликаты по телефону
        phone_groups = conn.execute(
            """SELECT phone, GROUP_CONCAT(id) as ids, GROUP_CONCAT(name) as names
               FROM people
               WHERE phone IS NOT NULL AND phone != ''
               GROUP BY phone
               HAVING COUNT(*) > 1"""
        ).fetchall()

        for group in phone_groups:
            ids = group["ids"].split(",")
            names = group["names"].split(",")
            duplicates.append({
                "type": "phone",
                "value": group["phone"],
                "ids": ids,
                "names": names,
                "count": len(ids),
            })

        # Дубликаты по имени (без телефона)
        name_groups = conn.execute(
            """SELECT name, GROUP_CONCAT(id) as ids
               FROM people
               WHERE name IS NOT NULL AND name != '' AND (phone IS NULL OR phone = '')
               GROUP BY LOWER(name)
               HAVING COUNT(*) > 1"""
        ).fetchall()

        for group in name_groups:
            ids = group["ids"].split(",")
            duplicates.append({
                "type": "name",
                "value": group["name"],
                "ids": ids,
                "names": [group["name"]] * len(ids),
                "count": len(ids),
            })

    return duplicates
