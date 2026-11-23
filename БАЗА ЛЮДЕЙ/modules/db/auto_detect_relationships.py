"""Автоматическое определение связей между контактами."""
from __future__ import annotations

from collections import defaultdict
from modules.db.get_connection import get_connection


def auto_detect_relationships() -> list[dict]:
    """Находит возможные связи на основе общих записей и телефонных книг."""
    suggestions = []

    with get_connection() as conn:
        # Связи по общим записям
        record_shares = defaultdict(list)
        records = conn.execute(
            "SELECT person_id, text FROM records WHERE text IS NOT NULL AND text != ''"
        ).fetchall()

        for r in records:
            words = set(r["text"].lower().split())
            for word in words:
                if len(word) > 3:
                    record_shares[word].append(r["person_id"])

        for word, person_ids in record_shares.items():
            if len(person_ids) >= 2:
                for i in range(len(person_ids)):
                    for j in range(i + 1, len(person_ids)):
                        if person_ids[i] != person_ids[j]:
                            suggestions.append({
                                "person1_id": person_ids[i],
                                "person2_id": person_ids[j],
                                "reason": f"Общее слово в записях: {word}",
                            })

        # Связи по телефонным книгам
        aliases = conn.execute("SELECT person_id, alias FROM aliases").fetchall()
        alias_map = defaultdict(list)
        for a in aliases:
            alias_map[a["alias"].lower()].append(a["person_id"])

        for alias, person_ids in alias_map.items():
            if len(person_ids) >= 2:
                for i in range(len(person_ids)):
                    for j in range(i + 1, len(person_ids)):
                        if person_ids[i] != person_ids[j]:
                            suggestions.append({
                                "person1_id": person_ids[i],
                                "person2_id": person_ids[j],
                                "reason": f"Общий псевдоним: {alias}",
                            })

        # Убираем дубликаты и уже существующие связи
        existing = conn.execute("SELECT person_id, related_person_id FROM person_relationships").fetchall()
        existing_set = {(r["person_id"], r["related_person_id"]) for r in existing}
        existing_set.update({(r["related_person_id"], r["person_id"]) for r in existing})

        unique_suggestions = []
        seen = set()
        for s in suggestions:
            key = (min(s["person1_id"], s["person2_id"]), max(s["person1_id"], s["person2_id"]))
            if key not in seen and key not in existing_set:
                seen.add(key)
                unique_suggestions.append(s)

        # Добавляем имена для отображения
        result = []
        for s in unique_suggestions[:50]:  # Ограничиваем 50 предложениями
            p1 = conn.execute("SELECT name FROM people WHERE id = ?", (s["person1_id"],)).fetchone()
            p2 = conn.execute("SELECT name FROM people WHERE id = ?", (s["person2_id"],)).fetchone()
            result.append({
                **s,
                "person1_name": p1["name"] if p1 else "Без имени",
                "person2_name": p2["name"] if p2 else "Без имени",
            })

        return result
