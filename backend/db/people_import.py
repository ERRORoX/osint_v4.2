"""Safe text/profile import helpers for People Intelligence."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from .database import get_db
from .people_store import create_person, update_person, _normalize

LABELS = {
    "телефон": "phone", "номер": "phone", "phone": "phone",
    "фио": "name", "имя": "name", "name": "name",
    "оператор": "operator", "operator": "operator",
    "страна": "country", "country": "country",
    "регион": "region", "region": "region",
    "город": "city", "city": "city",
    "адрес": "address", "address": "address",
    "дата рождения": "birth_date", "день рождения": "birth_date",
    "др": "birth_date", "birth date": "birth_date", "birth": "birth_date",
    "возраст": "age", "age": "age",
    "email": "email", "почта": "email", "e-mail": "email",
    "банк": "bank", "bank": "bank", "мобильный банк": "bank",
    "max": "max", "telegram": "telegram", "телеграм": "telegram", "tg": "telegram",
    "vk": "vk", "вконтакте": "vk", "instagram": "instagram", "инстаграм": "instagram",
    "facebook": "facebook", "whatsapp": "whatsapp", "tiktok": "tiktok",
    "телефонная книга": "phonebook", "телефонные книги": "phonebook", "phonebook": "phonebook",
}
LABEL_LINE = re.compile(r"^[^\nА-Яа-яA-Za-zЁё]*(?P<label>[А-Яа-яA-Za-zЁё][А-Яа-яA-Za-zЁё\s/.\-]{0,40}?)[ \t]*:[ \t]*(?P<value>.+?)\s*$", re.M)
EMAIL_RE = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.I)
URL_RE = re.compile(r"https?://[^\s)\]]+", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().\-]{6,}\d)(?!\w)")


def _norm_label(label):
    key = re.sub(r"\s+", " ", label.strip().lower()).replace("ё", "е")
    return LABELS.get(key, key)


def _phones(text):
    found, seen = [], set()
    for match in PHONE_RE.findall(text or ""):
        value = re.sub(r"[^\d+]", "", match)
        digits = re.sub(r"\D", "", value)
        if 9 <= len(digits) <= 15 and value not in seen:
            seen.add(value)
            found.append(value)
    return found


def _date(value):
    m = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})\b", value or "")
    if m:
        day, month, year = m.groups()
        year = year if len(year) == 4 else ("20" + year if int(year) < 50 else "19" + year)
        try:
            return datetime(int(year), int(month), int(day)).date().isoformat()
        except ValueError:
            return ""
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", value or "")
    return m.group(0) if m else ""


def _parse_block(raw):
    result = {"raw": raw.strip(), "full_name": "", "birth_date": "", "age": None,
              "city": "", "country": "", "region": "", "address": "", "operator": "",
              "bank": "", "phone": "", "email": "", "phones": [], "social": [],
              "aliases": [], "notes": ""}
    for match in LABEL_LINE.finditer(raw):
        kind, value = _norm_label(match.group("label")), match.group("value").strip()
        if not value:
            continue
        if kind == "phone":
            result["phones"].extend(_phones(value))
        elif kind == "name":
            result["full_name"] = value[:180]
        elif kind == "birth_date":
            result["birth_date"] = _date(value) or value[:30]
        elif kind == "age":
            age = re.search(r"\d{1,3}", value)
            result["age"] = int(age.group()) if age else None
        elif kind in ("city", "country", "region", "address", "operator", "bank"):
            result[kind] = value[:500]
        elif kind == "email":
            found = EMAIL_RE.findall(value)
            result["email"] = found[0] if found else value[:180]
        elif kind == "phonebook":
            for part in re.split(r"[,;|/]", value):
                part = part.strip()
                if _phones(part):
                    result["phones"].extend(_phones(part))
                elif part:
                    result["aliases"].append(part[:180])
        elif kind in ("telegram", "vk", "instagram", "facebook", "whatsapp", "tiktok", "max"):
            urls = URL_RE.findall(value)
            result["social"].append({"platform": kind, "title": value[:180], "url": urls[0] if urls else "", "extra": "", "raw": value[:1000]})
    if not result["full_name"]:
        # Fallback to a plausible Cyrillic/Latin full name.
        m = re.search(r"\b([А-ЯЁA-Z][а-яёa-z]{1,30}\s+[А-ЯЁA-Z][а-яёa-z]{1,30}(?:\s+[А-ЯЁA-Z][а-яёa-z]{1,30})?)\b", raw)
        if m:
            result["full_name"] = m.group(1)
    if not result["phones"]:
        result["phones"] = _phones(raw)
    # Remove duplicate numbers while preserving order.
    result["phones"] = list(dict.fromkeys(result["phones"]))
    result["phone"] = result["phones"][0] if result["phones"] else ""
    if not result["email"]:
        emails = EMAIL_RE.findall(raw)
        result["email"] = emails[0] if emails else ""
    if not result["birth_date"]:
        result["birth_date"] = _date(raw)
    return result


def parse_people_text(raw_text):
    text = str(raw_text or "").strip()
    if not text:
        raise ValueError("Вставьте текст для разбора.")
    if len(text) > 500_000:
        raise ValueError("Максимальный размер текста для импорта — 500 КБ.")
    blocks = [text]
    for separator in (r"\n-{3,}\n", r"\n={3,}\n", r"\n\*{3,}\n"):
        next_blocks = []
        for block in blocks:
            next_blocks.extend(part.strip() for part in re.split(separator, block) if part.strip())
        blocks = next_blocks
    paragraphs = []
    for block in blocks:
        paragraphs.extend(part.strip() for part in re.split(r"\n\s*\n+", block) if part.strip())
    grouped, current, current_has_phone = [], "", False
    for paragraph in paragraphs:
        paragraph_has_phone = bool(_phones(paragraph))
        if current and current_has_phone and paragraph_has_phone:
            grouped.append(current)
            current = paragraph
            current_has_phone = True
        else:
            current = (current + "\n\n" + paragraph).strip() if current else paragraph
            current_has_phone = current_has_phone or paragraph_has_phone
    if current:
        grouped.append(current)
    parsed = [_parse_block(block) for block in grouped]
    return [item for item in parsed if item["phones"] or item["email"] or item["full_name"] or item["raw"]]


def find_import_candidates(profile, investigation_id=None):
    """Find possible duplicates globally unless a legacy case scope is requested."""
    values = []
    for phone in profile.get("phones", []):
        values.append(("phone", phone, _normalize("phone", phone)))
    if profile.get("email"):
        values.append(("email", profile["email"], _normalize("email", profile["email"])))
    candidates = {}
    scope = " AND p.investigation_id=?" if investigation_id else ""
    with get_db() as conn:
        for kind, value, normalized in values:
            params = (kind, normalized, investigation_id) if investigation_id else (kind, normalized)
            rows = conn.execute(
                f"""SELECT DISTINCT p.id, p.full_name, p.phone, i.value
                    FROM person_identifiers i JOIN people p ON p.id=i.person_id
                    WHERE i.kind=? AND i.normalized_value=?{scope} LIMIT 10""",
                params,
            ).fetchall()
            for row in rows:
                candidates[row["id"]] = {"id": row["id"], "full_name": row["full_name"],
                    "phone": row["phone"], "match_reason": f"{kind}: {row['value']}"}
        name = (profile.get("full_name") or "").strip()
        if name:
            if investigation_id:
                rows = conn.execute(
                    """SELECT id, full_name, phone FROM people
                       WHERE investigation_id=? AND full_name LIKE ? COLLATE NOCASE LIMIT 10""",
                    (investigation_id, f"%{name}%"),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT id, full_name, phone FROM people
                       WHERE full_name LIKE ? COLLATE NOCASE LIMIT 10""",
                    (f"%{name}%",),
                ).fetchall()
            for row in rows:
                candidates.setdefault(row["id"], {"id": row["id"], "full_name": row["full_name"],
                    "phone": row["phone"], "match_reason": "похожее имя"})
    return list(candidates.values())


def preview_people_import(raw_text, investigation_id=None):
    items = []
    for index, profile in enumerate(parse_people_text(raw_text), 1):
        items.append({"index": index, "profile": profile,
                      "candidates": find_import_candidates(profile, investigation_id)})
    return {"items": items, "count": len(items)}


def commit_people_import(items, investigation_id=None):
    if not isinstance(items, list) or not items or len(items) > 500:
        raise ValueError("Передайте от 1 до 500 подготовленных записей.")
    stats = {"created": 0, "updated": 0, "records_added": 0, "identifiers_added": 0,
             "social_profiles_added": 0, "aliases_added": 0}
    prepared = []
    for item in items:
        profile = item.get("profile") if isinstance(item, dict) else None
        if not isinstance(profile, dict):
            continue
        target_id = item.get("person_id")
        force_new = bool(item.get("force_new"))
        candidates = find_import_candidates(profile, investigation_id)
        if target_id:
            with get_db() as conn:
                if investigation_id:
                    row = conn.execute(
                        "SELECT id FROM people WHERE id=? AND investigation_id=?",
                        (int(target_id), investigation_id),
                    ).fetchone()
                else:
                    row = conn.execute("SELECT id FROM people WHERE id=?", (int(target_id),)).fetchone()
            if not row:
                raise ValueError("Выбранный профиль не найден в базе людей.")
        elif not force_new and candidates:
            raise ValueError("Для совпадающих данных выберите существующий профиль или явно создайте новый.")
        prepared.append((profile, int(target_id) if target_id else None))

    with get_db() as conn:
        for profile, target_id in prepared:
            if target_id:
                if investigation_id:
                    current = conn.execute(
                        "SELECT * FROM people WHERE id=? AND investigation_id=?",
                        (target_id, investigation_id),
                    ).fetchone()
                else:
                    current = conn.execute("SELECT * FROM people WHERE id=?", (target_id,)).fetchone()
                changes = {}
                for field in ("full_name", "birth_date", "city", "country", "notes"):
                    if profile.get(field) and not current[field]:
                        changes[field] = str(profile[field])[:5000]
                if changes:
                    assignments = ", ".join(f"{field}=?" for field in changes)
                    conn.execute(f"UPDATE people SET {assignments}, updated_at=datetime('now') WHERE id=?",
                                 (*changes.values(), target_id))
                person_id = target_id
                stats["updated"] += 1
            else:
                name = profile.get("full_name") or profile.get("phone") or profile.get("email") or "Неизвестный контакт"
                cur = conn.execute(
                    """INSERT INTO people
                       (investigation_id, full_name, birth_date, city, country, notes)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (investigation_id, str(name)[:180], str(profile.get("birth_date") or "")[:20],
                     str(profile.get("city") or "")[:120], str(profile.get("country") or "")[:120],
                     str(profile.get("notes") or "")[:5000]),
                )
                person_id = cur.lastrowid
                stats["created"] += 1
            identifiers = [("phone", value) for value in profile.get("phones", [])[:30]]
            if profile.get("email"):
                identifiers.append(("email", profile["email"]))
            for kind, value in identifiers:
                value = str(value or "").strip()[:500]
                if not value:
                    continue
                normalized = _normalize(kind, value)
                cur = conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers
                       (person_id, kind, value, normalized_value, confidence)
                       VALUES (?, ?, ?, ?, 'unverified')""",
                    (person_id, kind, value, normalized),
                )
                stats["identifiers_added"] += max(cur.rowcount, 0)
                if kind == "phone" and value != profile.get("phone"):
                    conn.execute("INSERT OR IGNORE INTO person_extra_phones (person_id, phone, label) VALUES (?, ?, 'импорт')",
                                 (person_id, value))
            for social in profile.get("social", [])[:30]:
                conn.execute(
                    """INSERT INTO person_social_profiles
                       (person_id, platform, title, url, extra, raw)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (person_id, str(social.get("platform") or "")[:40],
                     str(social.get("title") or "")[:180], str(social.get("url") or "")[:1500],
                     str(social.get("extra") or "")[:500], str(social.get("raw") or "")[:2000]),
                )
                stats["social_profiles_added"] += 1
            for alias in profile.get("aliases", [])[:50]:
                alias = str(alias or "").strip()[:180]
                if alias:
                    conn.execute("INSERT INTO person_aliases (person_id, alias, source) VALUES (?, ?, 'импорт текста')",
                                 (person_id, alias))
                    stats["aliases_added"] += 1
            raw = str(profile.get("raw") or "").strip()
            if raw:
                conn.execute(
                    """INSERT INTO person_records
                       (person_id, text, category, raw_text, created_at)
                       VALUES (?, ?, 'import', ?, ?)""",
                    (person_id, raw[:5000], raw[:10000], datetime.now(timezone.utc).isoformat(timespec="seconds")),
                )
                stats["records_added"] += 1
    return stats
