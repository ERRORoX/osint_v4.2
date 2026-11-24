"""Analytics, duplicate detection and safe profile merge for People Intelligence."""
from __future__ import annotations

from .database import get_db


def find_people_duplicates(investigation_id):
    groups = []
    with get_db() as conn:
        rows = conn.execute(
            """SELECT i.kind, i.normalized_value, MIN(i.value) AS value,
                      GROUP_CONCAT(DISTINCT p.id) AS person_ids
               FROM person_identifiers i
               JOIN people p ON p.id=i.person_id
               WHERE p.investigation_id=? AND i.normalized_value<>''
               GROUP BY i.kind, i.normalized_value
               HAVING COUNT(DISTINCT p.id)>1
               ORDER BY COUNT(DISTINCT p.id) DESC LIMIT 200""",
            (investigation_id,),
        ).fetchall()
        for row in rows:
            ids = [int(value) for value in (row["person_ids"] or "").split(",") if value]
            if len(ids) < 2:
                continue
            people = conn.execute(
                "SELECT id, full_name, phone, email FROM people WHERE investigation_id=? AND id IN (" +
                ",".join("?" for _ in ids) + ") ORDER BY full_name",
                (investigation_id, *ids),
            ).fetchall()
            groups.append({"kind": row["kind"], "value": row["value"],
                           "people": [dict(person) for person in people]})
    return groups


def merge_people_profiles(source_id, target_id, investigation_id):
    source_id, target_id = int(source_id), int(target_id)
    if source_id == target_id:
        raise ValueError("Нельзя объединить профиль с самим собой.")
    with get_db() as conn:
        source = conn.execute(
            "SELECT * FROM people WHERE id=? AND investigation_id=?",
            (source_id, investigation_id),
        ).fetchone()
        target = conn.execute(
            "SELECT * FROM people WHERE id=? AND investigation_id=?",
            (target_id, investigation_id),
        ).fetchone()
        if not source or not target:
            raise ValueError("Оба профиля должны находиться в текущем расследовании.")

        fill_fields = ("birth_date", "city", "country", "notes", "phone", "email",
                       "operator", "address", "region", "legacy_max", "bank", "age", "avatar")
        updates = {field: source[field] for field in fill_fields
                   if field in source.keys() and not target[field] and source[field]}
        if updates:
            conn.execute(
                "UPDATE people SET " + ", ".join(f"{field}=?" for field in updates) +
                ", updated_at=datetime('now') WHERE id=?",
                (*updates.values(), target_id),
            )

        # Identifiers have a per-person uniqueness constraint; copy then remove duplicates.
        identifiers = conn.execute(
            "SELECT kind, value, normalized_value, source_url, confidence FROM person_identifiers WHERE person_id=?",
            (source_id,),
        ).fetchall()
        for item in identifiers:
            conn.execute(
                """INSERT OR IGNORE INTO person_identifiers
                   (person_id, kind, value, normalized_value, source_url, confidence)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (target_id, item["kind"], item["value"], item["normalized_value"],
                 item["source_url"], item["confidence"]),
            )
        conn.execute("DELETE FROM person_identifiers WHERE person_id=?", (source_id,))

        for table in ("person_sources", "person_records", "person_media", "person_social_profiles",
                      "person_aliases", "person_extra_phones", "person_reminders", "person_import_history"):
            conn.execute(f"UPDATE {table} SET person_id=? WHERE person_id=?", (target_id, source_id))

        tags = conn.execute("SELECT tag_id FROM person_tags WHERE person_id=?", (source_id,)).fetchall()
        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)",
                         (target_id, tag["tag_id"]))
        conn.execute("DELETE FROM person_tags WHERE person_id=?", (source_id,))

        links = conn.execute(
            "SELECT * FROM person_relationships WHERE person_id=? OR related_person_id=?",
            (source_id, source_id),
        ).fetchall()
        for link in links:
            left = target_id if link["person_id"] == source_id else link["person_id"]
            right = target_id if link["related_person_id"] == source_id else link["related_person_id"]
            if left != right:
                conn.execute(
                    """INSERT OR IGNORE INTO person_relationships
                       (investigation_id, person_id, related_person_id, relationship_type, notes, source_url, confidence, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (investigation_id, left, right, link["relationship_type"], link["notes"],
                     link["source_url"], link["confidence"], link["created_at"]),
                )
        conn.execute("DELETE FROM person_relationships WHERE person_id=? OR related_person_id=?",
                     (source_id, source_id))
        conn.execute(
            "UPDATE person_audit_log SET entity_id=? WHERE entity_type='person' AND entity_id=?",
            (target_id, source_id),
        )
        conn.execute("DELETE FROM people WHERE id=? AND investigation_id=?", (source_id, investigation_id))
    return {"success": True, "source_id": source_id, "target_id": target_id}


def get_people_analytics(investigation_id):
    with get_db() as conn:
        def grouped(sql):
            return [dict(row) for row in conn.execute(sql, (investigation_id,)).fetchall()]
        totals = conn.execute(
            """SELECT COUNT(*) AS people,
                      (SELECT COUNT(*) FROM person_identifiers i JOIN people p ON p.id=i.person_id WHERE p.investigation_id=?) AS identifiers,
                      (SELECT COUNT(*) FROM person_records r JOIN people p ON p.id=r.person_id WHERE p.investigation_id=?) AS records,
                      (SELECT COUNT(*) FROM person_media m JOIN people p ON p.id=m.person_id WHERE p.investigation_id=?) AS media,
                      (SELECT COUNT(*) FROM person_relationships WHERE investigation_id=?) AS relationships
               FROM people WHERE investigation_id=?""",
            (investigation_id, investigation_id, investigation_id, investigation_id, investigation_id),
        ).fetchone()
        countries = grouped("SELECT COALESCE(NULLIF(country,''),'Не указана') AS label, COUNT(*) AS count FROM people WHERE investigation_id=? GROUP BY label ORDER BY count DESC LIMIT 20")
        operators = grouped("SELECT COALESCE(NULLIF(operator,''),'Не указан') AS label, COUNT(*) AS count FROM people WHERE investigation_id=? GROUP BY label ORDER BY count DESC LIMIT 20")
        ages = grouped("SELECT age AS label, COUNT(*) AS count FROM people WHERE investigation_id=? AND age IS NOT NULL GROUP BY age ORDER BY age")
        return {"totals": dict(totals), "countries": countries, "operators": operators, "ages": ages}


def suggest_people_relationships(investigation_id):
    """Return reviewable relationship candidates based on shared aliases; never auto-link."""
    suggestions = []
    with get_db() as conn:
        rows = conn.execute(
            """SELECT lower(trim(a.alias)) AS alias_key, MIN(a.alias) AS alias,
                      GROUP_CONCAT(DISTINCT p.id) AS ids
               FROM person_aliases a JOIN people p ON p.id=a.person_id
               WHERE p.investigation_id=? AND trim(a.alias)<>''
               GROUP BY lower(trim(a.alias))
               HAVING COUNT(DISTINCT p.id)>1
               ORDER BY COUNT(DISTINCT p.id) DESC LIMIT 100""",
            (investigation_id,),
        ).fetchall()
        existing = conn.execute(
            "SELECT person_id, related_person_id FROM person_relationships WHERE investigation_id=?",
            (investigation_id,),
        ).fetchall()
        known = set()
        for row in existing:
            known.add((min(row["person_id"], row["related_person_id"]),
                       max(row["person_id"], row["related_person_id"])))
        for row in rows:
            ids = [int(value) for value in (row["ids"] or "").split(",") if value]
            if len(ids) > 12:
                ids = ids[:12]
            for index, left in enumerate(ids):
                for right in ids[index + 1:]:
                    key = (min(left, right), max(left, right))
                    if key in known:
                        continue
                    known.add(key)
                    people = conn.execute(
                        "SELECT id, full_name FROM people WHERE investigation_id=? AND id IN (?,?)",
                        (investigation_id, left, right),
                    ).fetchall()
                    if len(people) == 2:
                        names = {person["id"]: person["full_name"] for person in people}
                        suggestions.append({"person1_id": left, "person2_id": right,
                            "person1_name": names[left], "person2_name": names[right],
                            "reason": "Общий псевдоним / имя в телефонной книге: " + row["alias"]})
                    if len(suggestions) >= 50:
                        return suggestions
    return suggestions
