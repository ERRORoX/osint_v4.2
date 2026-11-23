"""Ищет кандидатов в БД, кому могут принадлежать данные."""
from __future__ import annotations

from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def find_person_candidates(profile: dict) -> list[dict]:
    """
    Возвращает список возможных контактов:
    [{id, name, phone, match_reason}]
    """
    candidates = {}
    phones = list(profile.get("phones") or [])
    if profile.get("phone") and profile["phone"] not in phones:
        phones.insert(0, profile["phone"])
    phones = [normalize_phone(p) for p in phones if p]
    name = (profile.get("name") or "").strip()

    with get_connection() as conn:
        for phone in phones:
            if not phone:
                continue
            row = conn.execute(
                "SELECT id, name, phone FROM people WHERE phone = ?", (phone,)
            ).fetchone()
            if row:
                candidates[row["id"]] = {
                    "id": row["id"],
                    "name": row["name"],
                    "phone": row["phone"],
                    "match_reason": f"телефон {row['phone']}",
                }
            extra = conn.execute(
                """SELECT p.id, p.name, p.phone, ep.phone AS extra
                   FROM extra_phones ep JOIN people p ON p.id = ep.person_id
                   WHERE ep.phone = ?""",
                (phone,),
            ).fetchone()
            if extra and extra["id"] not in candidates:
                candidates[extra["id"]] = {
                    "id": extra["id"],
                    "name": extra["name"],
                    "phone": extra["phone"],
                    "match_reason": f"доп. телефон {extra['extra']}",
                }

        if name:
            rows = conn.execute(
                "SELECT id, name, phone FROM people WHERE name LIKE ? COLLATE NOCASE LIMIT 10",
                (f"%{name}%",),
            ).fetchall()
            for row in rows:
                if row["id"] in candidates:
                    continue
                candidates[row["id"]] = {
                    "id": row["id"],
                    "name": row["name"],
                    "phone": row["phone"],
                    "match_reason": f"имя похоже: {row['name']}",
                }

            # поиск по псевдонимам
            rows = conn.execute(
                """SELECT p.id, p.name, p.phone, a.alias
                   FROM aliases a JOIN people p ON p.id = a.person_id
                   WHERE a.alias LIKE ? COLLATE NOCASE LIMIT 10""",
                (f"%{name}%",),
            ).fetchall()
            for row in rows:
                if row["id"] in candidates:
                    continue
                candidates[row["id"]] = {
                    "id": row["id"],
                    "name": row["name"],
                    "phone": row["phone"],
                    "match_reason": f"псевдоним: {row['alias']}",
                }

    return list(candidates.values())
