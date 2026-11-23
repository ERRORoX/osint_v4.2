"""Импортирует сырой текст в базу: создаёт контакты и записи."""
from __future__ import annotations
from typing import Optional
from modules.db.calculate_age import calculate_age
from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone
from modules.db.get_or_create_person import get_or_create_person
from modules.db.update_person import update_person
from modules.db.add_record import add_record
from modules.parser.split_blocks import split_blocks
from modules.parser.parse_block import parse_block

def import_text(raw_text: str, default_phone: Optional[str] = None) -> dict:
    blocks = split_blocks(raw_text)
    stats = {"blocks": 0, "people_created": 0, "records_added": 0, "errors": []}

    with get_connection() as conn:
        existing_phones = {
            row["phone"] for row in conn.execute("SELECT phone FROM people").fetchall()
        }

    for block in blocks:
        parsed = parse_block(block)
        phone = parsed["phones"][0] if parsed["phones"] else default_phone
        if not phone:
            stats["errors"].append(f"Нет телефона: {block[:80]}...")
            continue

        norm_phone = normalize_phone(phone)
        is_new = norm_phone not in existing_phones
        person_id = get_or_create_person(phone, parsed["name"])
        if is_new:
            existing_phones.add(norm_phone)
            stats["people_created"] += 1

        if parsed["email"]:
            update_person(person_id, email=parsed["email"])

        if parsed["date"]:
            calculated_age = calculate_age(parsed["date"])
            if calculated_age:
                update_person(person_id, birth_date=parsed["date"], age=calculated_age)

        add_record(
            person_id=person_id,
            text=parsed["text"],
            record_date=parsed["date"],
            record_time=parsed["time"],
            category=parsed["category"],
            raw_text=parsed["raw"],
        )
        stats["blocks"] += 1
        stats["records_added"] += 1

    return stats
