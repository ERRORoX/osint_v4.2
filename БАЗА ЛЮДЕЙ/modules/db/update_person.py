"""Обновляет поля контакта (имя, телефон, email, заметки, оператор...)."""
from __future__ import annotations

from modules.db.calculate_age import calculate_age
from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone

ALLOWED = {
    "name", "phone", "email", "notes", "operator", "country",
    "birth_date", "age", "city", "address", "is_favorite", "avatar",
    "region", "max", "bank",
}


def update_person(person_id: int, **fields) -> None:
    updates = {k: v for k, v in fields.items() if k in ALLOWED and v is not None}
    if not updates:
        return
    if "phone" in updates:
        updates["phone"] = normalize_phone(updates["phone"])
    if "age" in updates and updates["age"] != "":
        try:
            updates["age"] = int(updates["age"])
        except (TypeError, ValueError):
            updates.pop("age", None)
    if "is_favorite" in updates:
        updates["is_favorite"] = 1 if updates["is_favorite"] else 0
    if "birth_date" in updates:
        calculated_age = calculate_age(updates["birth_date"])
        if calculated_age is not None:
            updates["age"] = calculated_age
    sets = ", ".join(f"{k} = ?" for k in updates)
    vals = list(updates.values()) + [person_id]
    with get_connection() as conn:
        conn.execute(
            f"UPDATE people SET {sets}, updated_at = datetime('now','localtime') WHERE id = ?",
            vals,
        )
