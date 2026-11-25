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
    phone_numbers = fields.pop("phone_numbers", None)
    normalized_phones = None
    if phone_numbers is not None:
        if isinstance(phone_numbers, str):
            phone_numbers = phone_numbers.replace(",", "\\n").replace(";", "\\n").splitlines()
        normalized_phones = []
        for value in phone_numbers or []:
            normalized = normalize_phone(str(value or "").strip())
            if normalized and normalized not in normalized_phones:
                normalized_phones.append(normalized)
        fields["phone"] = normalized_phones[0] if normalized_phones else ""

    updates = {k: v for k, v in fields.items() if k in ALLOWED and v is not None}
    if not updates and normalized_phones is None:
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
        if updates:
            conn.execute(
                f"UPDATE people SET {sets}, updated_at = datetime('now','localtime') WHERE id = ?",
                vals,
            )
        if normalized_phones is not None:
            primary = normalized_phones[0] if normalized_phones else ""
            extras = normalized_phones[1:]
            if extras:
                placeholders = ",".join("?" for _ in extras)
                conn.execute(
                    f"DELETE FROM extra_phones WHERE person_id = ? AND phone NOT IN ({placeholders})",
                    [person_id, *extras],
                )
            else:
                conn.execute("DELETE FROM extra_phones WHERE person_id = ?", (person_id,))
            if primary:
                conn.execute(
                    "DELETE FROM extra_phones WHERE person_id = ? AND phone = ?",
                    (person_id, primary),
                )
            for extra in extras:
                conn.execute(
                    "INSERT OR IGNORE INTO extra_phones (person_id, phone, label) VALUES (?, ?, ?)",
                    (person_id, extra, "Основная информация"),
                )
