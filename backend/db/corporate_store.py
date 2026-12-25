"""SQLite persistence for the Corporate Intelligence workspace."""
import json
from datetime import datetime, timezone
from .database import get_db


def init_corporate_store():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS corporate_intelligence_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO corporate_intelligence_state (id, state_json, updated_at) VALUES (1, ?, ?)",
            (json.dumps({"companies": [], "relations": []}, ensure_ascii=False), datetime.now(timezone.utc).isoformat()),
        )


def get_corporate_state():
    with get_db() as conn:
        row = conn.execute(
            "SELECT state_json, updated_at FROM corporate_intelligence_state WHERE id = 1"
        ).fetchone()
    if not row:
        return {"companies": [], "relations": [], "updated_at": None}
    try:
        state = json.loads(row["state_json"])
    except (TypeError, ValueError):
        state = {"companies": [], "relations": []}
    if not isinstance(state, dict):
        state = {"companies": [], "relations": []}
    state["updated_at"] = row["updated_at"]
    return state


def save_corporate_state(state):
    payload = {"companies": state["companies"], "relations": state["relations"]}
    updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with get_db() as conn:
        conn.execute(
            """INSERT INTO corporate_intelligence_state (id, state_json, updated_at)
               VALUES (1, ?, ?)
               ON CONFLICT(id) DO UPDATE SET state_json = excluded.state_json,
                                             updated_at = excluded.updated_at""",
            (encoded, updated_at),
        )
    return updated_at
