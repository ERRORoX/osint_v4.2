"""Готовит строки для экспорта CSV/Excel."""
from __future__ import annotations
from typing import Optional
from modules.db.get_all_people import get_all_people
from modules.db.get_person import get_person

def get_export_rows(tag_id: Optional[int] = None) -> list[dict]:
    people = get_all_people(tag_id=tag_id, sort="name")
    rows = []
    for p in people:
        data = get_person(p["id"])
        person = data["person"]
        tag_names = ", ".join(t["name"] for t in data["tags"])
        aliases = ", ".join(a["alias"] for a in data.get("aliases") or [])
        extra = ", ".join(x["phone"] for x in data.get("extra_phones") or [])
        social = "; ".join(
            f"{s['platform']}: {s.get('title') or ''} {s.get('url') or ''}".strip()
            for s in data.get("social") or []
        )
        base = {
            "person_id": p["id"],
            "id": p["id"],
            "name": person.get("name") or "",
            "phone": person.get("phone") or "",
            "extra_phones": extra,
            "email": person.get("email") or "",
            "operator": person.get("operator") or "",
            "country": person.get("country") or "",
            "city": person.get("city") or "",
            "address": person.get("address") or "",
            "birth_date": person.get("birth_date") or "",
            "age": person.get("age") or "",
            "notes": person.get("notes") or "",
            "tags": tag_names,
            "aliases": aliases,
            "social": social,
            "media_count": p.get("media_count") or 0,
            "records_count": p.get("record_count") or 0,
        }
        if data["records"]:
            for r in data["records"]:
                rows.append({
                    **base,
                    "record_date": r.get("record_date") or "",
                    "record_time": r.get("record_time") or "",
                    "category": r.get("category") or "",
                    "text": r.get("text") or "",
                })
        else:
            rows.append({**base, "record_date": "", "record_time": "", "category": "", "text": ""})
    return rows
