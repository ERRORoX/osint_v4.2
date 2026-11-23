"""Полная карточка контакта: данные, записи, медиа, теги, соцсети, псевдонимы."""
from __future__ import annotations

from typing import Optional

from modules.db.get_aliases import get_aliases
from modules.db.get_connection import get_connection
from modules.db.get_person_tags import get_person_tags
from modules.db.get_social_profiles import get_social_profiles
from modules.db.get_extra_phones import get_extra_phones
from modules.db.get_relationships import get_relationships
from modules.db.get_reminders import get_reminders


def get_person(person_id: int) -> Optional[dict]:
    with get_connection() as conn:
        person = conn.execute("SELECT * FROM people WHERE id = ?", (person_id,)).fetchone()
        if not person:
            return None
        records = conn.execute(
            """SELECT * FROM records WHERE person_id = ?
               ORDER BY COALESCE(record_date,'' ) DESC, COALESCE(record_time,'') DESC, id DESC""",
            (person_id,),
        ).fetchall()
        media = conn.execute(
            "SELECT * FROM media WHERE person_id = ? ORDER BY created_at DESC",
            (person_id,),
        ).fetchall()
        return {
            "person": dict(person),
            "records": [dict(r) for r in records],
            "media": [dict(m) for m in media],
            "tags": get_person_tags(person_id, conn),
            "social": get_social_profiles(person_id, conn),
            "aliases": get_aliases(person_id, conn),
            "extra_phones": get_extra_phones(person_id, conn),
            "relationships": get_relationships(person_id),
            "reminders": get_reminders(person_id),
        }
