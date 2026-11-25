"""Безопасное слияние source → target с переносом связанных данных."""
from __future__ import annotations

from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def merge_people(source_id: int, target_id: int) -> dict:
    if source_id == target_id:
        raise ValueError("Нельзя слить контакт сам с собой")

    with get_connection() as conn:
        src = conn.execute("SELECT * FROM people WHERE id = ?", (source_id,)).fetchone()
        dst = conn.execute("SELECT * FROM people WHERE id = ?", (target_id,)).fetchone()
        if not src or not dst:
            raise ValueError("Контакт не найден")
        src, dst = dict(src), dict(dst)

        # Заполняем пустые поля целевого профиля; заметки сохраняем обе.
        fillable = ("name", "email", "operator", "country", "birth_date", "age",
                    "city", "address", "region", "max", "bank", "avatar")
        updates = {}
        for key in fillable:
            if not dst.get(key) and src.get(key):
                updates[key] = src[key]
        if src.get("notes"):
            old_notes = (dst.get("notes") or "").strip()
            new_notes = src["notes"].strip()
            if new_notes and new_notes not in old_notes:
                updates["notes"] = (old_notes + "\n\n" + new_notes).strip()
        if updates:
            assignments = ", ".join(f"{key} = ?" for key in updates)
            conn.execute(
                f"UPDATE people SET {assignments}, updated_at = datetime('now','localtime') WHERE id = ?",
                (*updates.values(), target_id)
            )

        # Основной номер источника переносим как дополнительный, не теряя уникальные номера.
        existing_phones = conn.execute(
            "SELECT phone FROM extra_phones WHERE person_id = ?", (target_id,)
        ).fetchall()
        known = {normalize_phone(r["phone"]) for r in existing_phones}
        if dst.get("phone"):
            known.add(normalize_phone(dst["phone"]))
        source_phones = []
        if src.get("phone"):
            source_phones.append((src["phone"], "перенесён при объединении"))
        source_phones += [(r["phone"], r["label"]) for r in conn.execute(
            "SELECT phone, label FROM extra_phones WHERE person_id = ?", (source_id,)
        ).fetchall()]
        for phone, label in source_phones:
            normalized = normalize_phone(phone)
            if normalized and normalized not in known:
                conn.execute(
                    "INSERT OR IGNORE INTO extra_phones (person_id, phone, label) VALUES (?, ?, ?)",
                    (target_id, phone, label or "перенесён при объединении")
                )
                known.add(normalized)

        # Переносим записи, файлы, соцпрофили, псевдонимы и напоминания.
        for table in ("records", "media", "social_profiles", "aliases", "extra_phones", "reminders"):
            rows = conn.execute(f"SELECT * FROM {table} WHERE person_id = ?", (source_id,)).fetchall()
            columns = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            for row in rows:
                row = dict(row)
                row["person_id"] = target_id
                if table == "social_profiles":
                    exists = conn.execute(
                        "SELECT 1 FROM social_profiles WHERE person_id=? AND platform=? AND IFNULL(url,'')=IFNULL(?, '')",
                        (target_id, row.get("platform"), row.get("url"))
                    ).fetchone()
                    if exists:
                        conn.execute("DELETE FROM social_profiles WHERE id=?", (row["id"],))
                        continue
                if table == "aliases":
                    exists = conn.execute(
                        "SELECT 1 FROM aliases WHERE person_id=? AND lower(alias)=lower(?)",
                        (target_id, row.get("alias"))
                    ).fetchone()
                    if exists:
                        conn.execute("DELETE FROM aliases WHERE id=?", (row["id"],))
                        continue
                if table == "extra_phones":
                    if normalize_phone(row.get("phone")) in known:
                        conn.execute("DELETE FROM extra_phones WHERE id=?", (row["id"],))
                        continue
                    known.add(normalize_phone(row.get("phone")))
                conn.execute(f"UPDATE {table} SET person_id=? WHERE id=?", (target_id, row["id"]))

        # Переназначаем входящие/исходящие связи, исключая связь профиля с самим собой.
        conn.execute(
            "DELETE FROM person_relationships WHERE (person_id=? AND related_person_id=?) OR (person_id=? AND related_person_id=?)",
            (source_id, target_id, target_id, source_id)
        )
        conn.execute(
            "UPDATE OR IGNORE person_relationships SET person_id=? WHERE person_id=?",
            (target_id, source_id)
        )
        conn.execute(
            "UPDATE OR IGNORE person_relationships SET related_person_id=? WHERE related_person_id=?",
            (target_id, source_id)
        )
        conn.execute(
            "DELETE FROM person_relationships WHERE person_id=related_person_id"
        )

        for row in conn.execute("SELECT tag_id FROM person_tags WHERE person_id=?", (source_id,)).fetchall():
            conn.execute("INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)",
                         (target_id, row["tag_id"]))
        conn.execute("DELETE FROM person_tags WHERE person_id=?", (source_id,))
        conn.execute(
            "INSERT INTO audit_log (action, entity_type, entity_id, old_value, new_value) VALUES (?, ?, ?, ?, ?)",
            ("merge", "person", target_id, str(source_id), str(target_id))
        )
        # Удаляем исходную запись в той же транзакции. Медиафайлы остаются на диске и привязаны к target.
        conn.execute("DELETE FROM people WHERE id=?", (source_id,))

    return {"ok": True, "target_id": target_id, "source_id": source_id}
