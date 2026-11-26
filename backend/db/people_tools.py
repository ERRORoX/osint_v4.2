"""Analytics, duplicate detection and safe profile merge for People Intelligence."""
from __future__ import annotations

from .database import get_db


def find_people_duplicates(investigation_id=None):
    """Find duplicate identifiers across the entire People Database by default."""
    groups = []
    scope = " AND p.investigation_id=?" if investigation_id else ""
    with get_db() as conn:
        params = (investigation_id,) if investigation_id else ()
        rows = conn.execute(
            f"""SELECT i.kind, i.normalized_value, MIN(i.value) AS value,
                       GROUP_CONCAT(DISTINCT p.id) AS person_ids
                FROM person_identifiers i
                JOIN people p ON p.id=i.person_id
                WHERE i.normalized_value<>''{scope}
                GROUP BY i.kind, i.normalized_value
                HAVING COUNT(DISTINCT p.id)>1
                ORDER BY COUNT(DISTINCT p.id) DESC LIMIT 200""",
            params,
        ).fetchall()
        for row in rows:
            ids = [int(value) for value in (row["person_ids"] or "").split(",") if value]
            if len(ids) < 2:
                continue
            placeholders = ",".join("?" for _ in ids)
            people_sql = "SELECT id, full_name, phone, email FROM people WHERE id IN (" + placeholders + ")"
            people_params = list(ids)
            if investigation_id:
                people_sql += " AND investigation_id=?"
                people_params.append(investigation_id)
            people_sql += " ORDER BY full_name"
            people = conn.execute(people_sql, people_params).fetchall()
            groups.append({"kind": row["kind"], "value": row["value"],
                           "people": [dict(person) for person in people]})
    return groups


def merge_people_profiles(source_id, target_id, investigation_id=None):
    source_id, target_id = int(source_id), int(target_id)
    if source_id == target_id:
        raise ValueError("Нельзя объединить профиль с самим собой.")
    with get_db() as conn:
        if investigation_id:
            source = conn.execute(
                "SELECT * FROM people WHERE id=? AND investigation_id=?",
                (source_id, investigation_id),
            ).fetchone()
            target = conn.execute(
                "SELECT * FROM people WHERE id=? AND investigation_id=?",
                (target_id, investigation_id),
            ).fetchone()
        else:
            source = conn.execute("SELECT * FROM people WHERE id=?", (source_id,)).fetchone()
            target = conn.execute("SELECT * FROM people WHERE id=?", (target_id,)).fetchone()
        if not source or not target:
            raise ValueError("Оба профиля должны существовать в базе людей.")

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
                    (link["investigation_id"], left, right, link["relationship_type"], link["notes"],
                     link["source_url"], link["confidence"], link["created_at"]),
                )
        conn.execute("DELETE FROM person_relationships WHERE person_id=? OR related_person_id=?",
                     (source_id, source_id))
        conn.execute(
            "UPDATE person_audit_log SET entity_id=? WHERE entity_type='person' AND entity_id=?",
            (target_id, source_id),
        )
        if investigation_id:
            conn.execute("DELETE FROM people WHERE id=? AND investigation_id=?", (source_id, investigation_id))
        else:
            conn.execute("DELETE FROM people WHERE id=?", (source_id,))
    return {"success": True, "source_id": source_id, "target_id": target_id}


def get_people_analytics(investigation_id=None):
    """Return statistics for all people unless a legacy case scope is supplied."""
    with get_db() as conn:
        people_where = " WHERE investigation_id=?" if investigation_id else ""
        joined_where = " AND p.investigation_id=?" if investigation_id else ""
        relationship_where = " WHERE investigation_id=?" if investigation_id else ""
        params = (investigation_id,) if investigation_id else ()

        totals_sql = f"""SELECT COUNT(*) AS people,
            (SELECT COUNT(*) FROM person_identifiers i JOIN people p ON p.id=i.person_id WHERE 1=1{joined_where}) AS identifiers,
            (SELECT COUNT(*) FROM person_records r JOIN people p ON p.id=r.person_id WHERE 1=1{joined_where}) AS records,
            (SELECT COUNT(*) FROM person_media m JOIN people p ON p.id=m.person_id WHERE 1=1{joined_where}) AS media,
            (SELECT COUNT(*) FROM person_relationships{relationship_where}) AS relationships
            FROM people{people_where}"""
        totals = conn.execute(totals_sql, params * 5).fetchone()

        def grouped(sql):
            return [dict(row) for row in conn.execute(sql, params).fetchall()]

        countries = grouped(
            "SELECT COALESCE(NULLIF(country,''),'Не указана') AS label, COUNT(*) AS count "
            "FROM people" + people_where + " GROUP BY label ORDER BY count DESC LIMIT 20"
        )
        operators = grouped(
            "SELECT COALESCE(NULLIF(operator,''),'Не указан') AS label, COUNT(*) AS count "
            "FROM people" + people_where + " GROUP BY label ORDER BY count DESC LIMIT 20"
        )
        ages_where = " WHERE age IS NOT NULL" + (" AND investigation_id=?" if investigation_id else "")
        ages = grouped(
            "SELECT age AS label, COUNT(*) AS count FROM people" + ages_where + " GROUP BY age ORDER BY age"
        )
        return {"totals": dict(totals), "countries": countries, "operators": operators, "ages": ages}


def suggest_people_relationships(investigation_id=None):
    """Suggest reviewable relationships across all people; never auto-link."""
    suggestions = []
    scope = " AND p.investigation_id=?" if investigation_id else ""
    with get_db() as conn:
        rows = conn.execute(
            f"""SELECT lower(trim(a.alias)) AS alias_key, MIN(a.alias) AS alias,
                       GROUP_CONCAT(DISTINCT p.id) AS ids
                FROM person_aliases a JOIN people p ON p.id=a.person_id
                WHERE trim(a.alias)<>''{scope}
                GROUP BY lower(trim(a.alias))
                HAVING COUNT(DISTINCT p.id)>1
                ORDER BY COUNT(DISTINCT p.id) DESC LIMIT 100""",
            (investigation_id,) if investigation_id else (),
        ).fetchall()
        existing_sql = "SELECT person_id, related_person_id FROM person_relationships"
        existing_params = ()
        if investigation_id:
            existing_sql += " WHERE investigation_id=?"
            existing_params = (investigation_id,)
        existing = conn.execute(existing_sql, existing_params).fetchall()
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
                    if investigation_id:
                        people = conn.execute(
                            "SELECT id, full_name FROM people WHERE investigation_id=? AND id IN (?,?)",
                            (investigation_id, left, right),
                        ).fetchall()
                    else:
                        people = conn.execute(
                            "SELECT id, full_name FROM people WHERE id IN (?,?)",
                            (left, right),
                        ).fetchall()
                    if len(people) == 2:
                        names = {person["id"]: person["full_name"] for person in people}
                        suggestions.append({"person1_id": left, "person2_id": right,
                            "person1_name": names[left], "person2_name": names[right],
                            "reason": "Общий псевдоним / имя в телефонной книге: " + row["alias"]})
                    if len(suggestions) >= 50:
                        return suggestions
    return suggestions
