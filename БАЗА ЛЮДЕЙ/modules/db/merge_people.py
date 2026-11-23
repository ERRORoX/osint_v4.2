"""Сливает два контакта: source → target, source удаляется."""
from __future__ import annotations

from modules.db.delete_person import delete_person
from modules.db.get_connection import get_connection
from modules.db.get_person import get_person
from modules.db.update_person import update_person


def merge_people(source_id: int, target_id: int) -> dict:
    if source_id == target_id:
        raise ValueError("Нельзя слить контакт сам с собой")
    src = get_person(source_id)
    dst = get_person(target_id)
    if not src or not dst:
        raise ValueError("Контакт не найден")

    src_p = src["person"]
    dst_p = dst["person"]
    fill = {}
    for key in ("name", "email", "notes", "operator", "country", "birth_date", "age", "city", "address"):
        if not dst_p.get(key) and src_p.get(key):
            fill[key] = src_p[key]
    if fill:
        update_person(target_id, **fill)

    with get_connection() as conn:
        src_phone = src_p.get("phone")
        dst_phone = dst_p.get("phone")
        if src_phone and src_phone != dst_phone:
            conn.execute(
                "INSERT OR IGNORE INTO extra_phones (person_id, phone, label) VALUES (?, ?, ?)",
                (target_id, src_phone, "слияние"),
            )

        conn.execute(
            """DELETE FROM extra_phones WHERE person_id = ? AND phone IN (
                 SELECT phone FROM extra_phones WHERE person_id = ?
               )""",
            (source_id, target_id),
        )
        conn.execute(
            """DELETE FROM aliases WHERE person_id = ? AND lower(alias) IN (
                 SELECT lower(alias) FROM aliases WHERE person_id = ?
               )""",
            (source_id, target_id),
        )
        dst_social = conn.execute(
            "SELECT platform, IFNULL(url,'') AS url FROM social_profiles WHERE person_id = ?",
            (target_id,),
        ).fetchall()
        for s in dst_social:
            conn.execute(
                """DELETE FROM social_profiles
                   WHERE person_id = ? AND platform = ? AND IFNULL(url,'') = ?""",
                (source_id, s["platform"], s["url"]),
            )

        for table in ("records", "media", "social_profiles", "aliases", "extra_phones"):
            conn.execute(
                f"UPDATE {table} SET person_id = ? WHERE person_id = ?",
                (target_id, source_id),
            )

        tags = conn.execute(
            "SELECT tag_id FROM person_tags WHERE person_id = ?", (source_id,)
        ).fetchall()
        for t in tags:
            conn.execute(
                "INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)",
                (target_id, t["tag_id"]),
            )
        conn.execute("DELETE FROM person_tags WHERE person_id = ?", (source_id,))
        conn.execute(
            "UPDATE people SET updated_at = datetime('now','localtime') WHERE id = ?",
            (target_id,),
        )

    delete_person(source_id)
    return {"ok": True, "target_id": target_id, "source_id": source_id}
