"""Поиск потенциальных дубликатов по основным и дополнительным идентификаторам."""
from __future__ import annotations

from collections import defaultdict
from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone


def find_duplicates() -> list[dict]:
    """Ищет совпадения телефонов/email и отдельные группы одинаковых имён."""
    groups = defaultdict(lambda: {"ids": set(), "names": {}})
    with get_connection() as conn:
        people = conn.execute("SELECT id, name, phone, email FROM people ORDER BY id").fetchall()
        for person in people:
            pid = int(person["id"])
            name = (person["name"] or "").strip() or "Без имени"
            phones = [person["phone"]] if person["phone"] else []
            phones += [r["phone"] for r in conn.execute(
                "SELECT phone FROM extra_phones WHERE person_id = ?", (pid,)
            ).fetchall()]
            for raw in phones:
                normalized = normalize_phone(raw)
                if normalized:
                    key = ("phone", normalized)
                    groups[key]["ids"].add(pid)
                    groups[key]["names"][pid] = name
            email = (person["email"] or "").strip().casefold()
            if email:
                key = ("email", email)
                groups[key]["ids"].add(pid)
                groups[key]["names"][pid] = name

        # Одинаковые имена — только кандидаты для ручной проверки, не доказательство личности.
        name_groups = defaultdict(list)
        for person in people:
            name = " ".join((person["name"] or "").casefold().split())
            if name:
                name_groups[name].append(person)
        result = []
        for (kind, value), data in groups.items():
            ids = sorted(data["ids"])
            if len(ids) > 1:
                result.append({
                    "type": kind, "value": value, "ids": ids,
                    "names": [data["names"].get(pid, "Без имени") for pid in ids],
                    "count": len(ids), "confidence": "identifier",
                    "warning": "Совпадение идентификатора. Перед объединением проверьте, что это один человек."
                })
        for value, rows in name_groups.items():
            ids = sorted({int(r["id"]) for r in rows})
            if len(ids) > 1:
                result.append({
                    "type": "name", "value": rows[0]["name"], "ids": ids,
                    "names": [next((r["name"] for r in rows if int(r["id"]) == pid), "") for pid in ids],
                    "count": len(ids), "confidence": "review",
                    "warning": "Совпадает только имя. Это не подтверждает, что профили принадлежат одному человеку."
                })
    return sorted(result, key=lambda item: (item["type"] == "name", item["value"]))
