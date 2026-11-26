"""Load a user-owned private People Database seed once on first startup."""
from __future__ import annotations

import json
from pathlib import Path

from .database import get_db
from .people_store import create_person

_SEED_KEY = "user-private-people-seed-v1"
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_SEED_FILE = _PROJECT_ROOT / "data" / "private_people_seed.json"


def load_private_people_seed() -> int | None:
    """Import the private local seed once; never overwrite or delete existing profiles."""
    if not _SEED_FILE.is_file():
        return None
    try:
        payload = json.loads(_SEED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict) or not str(payload.get("full_name") or "").strip():
        return None

    with get_db() as conn:
        if conn.execute(
            "SELECT 1 FROM people_migrations WHERE migration_key=?", (_SEED_KEY,)
        ).fetchone():
            return None
        existing = conn.execute(
            "SELECT id FROM people WHERE full_name=? AND birth_date=? ORDER BY id LIMIT 1",
            (str(payload.get("full_name") or "").strip(), str(payload.get("birth_date") or "").strip()),
        ).fetchone()
        if existing:
            conn.execute(
                "INSERT OR REPLACE INTO people_migrations (migration_key, completed_at, stats_json) VALUES (?, datetime('now'), ?)",
                (_SEED_KEY, json.dumps({"status": "existing-profile-preserved", "person_id": int(existing["id"])})),
            )
            return int(existing["id"])

    person_id = create_person(payload, investigation_id=None)
    records = payload.get("records") if isinstance(payload.get("records"), list) else []
    with get_db() as conn:
        for item in records:
            if not isinstance(item, dict):
                continue
            conn.execute(
                """INSERT INTO person_records
                   (person_id, text, record_date, record_time, category, raw_text)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    person_id,
                    str(item.get("text") or "")[:5000],
                    str(item.get("record_date") or "")[:20],
                    str(item.get("record_time") or "")[:20],
                    str(item.get("category") or "info")[:40],
                    str(item.get("raw_text") or "")[:10000],
                ),
            )
        conn.execute(
            "INSERT OR REPLACE INTO people_migrations (migration_key, completed_at, stats_json) VALUES (?, datetime('now'), ?)",
            (_SEED_KEY, json.dumps({"status": "inserted", "person_id": person_id, "records": len(records)})),
        )
    return person_id
