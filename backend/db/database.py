"""
Модуль SQLite: подключение, инициализация схемы, сохранение/чтение истории запусков.
Не зависит от инструментов — только от схемы БД.
"""
import sqlite3
import json
import os
from contextlib import contextmanager
from typing import Any, Generator, Optional

# Путь к БД рядом с проектом.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _database_file_exists(path: str) -> bool:
    """True only for an existing, non-empty SQLite file."""
    try:
        return os.path.isfile(path) and os.path.getsize(path) > 0
    except OSError:
        return False


def _database_people_count(path: str) -> int | None:
    """Read the profile count without modifying the candidate database."""
    if not _database_file_exists(path):
        return None
    try:
        uri = "file:" + path.replace("\\", "/") + "?mode=ro"
        import sqlite3
        with sqlite3.connect(uri, uri=True, timeout=1) as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='people'"
            ).fetchone()
            if not row or not row[0]:
                return 0
            return int(conn.execute("SELECT COUNT(*) FROM people").fetchone()[0])
    except (OSError, ValueError, ImportError):
        return None
    except Exception:
        # A corrupt, locked, or incompatible candidate must not be modified here.
        return None


def _resolve_db_path() -> str:
    """Choose the existing user database; never replace it with a new empty file.

    OSINT_DB_PATH explicitly overrides discovery. If data/ contains only an empty
    People table while backend/ contains saved profiles, use the latter. If both
    contain profiles, keep the canonical data/ database to avoid guessing which
    newer records the user intends to keep.
    """
    override = os.environ.get("OSINT_DB_PATH", "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))

    data_path = os.path.join(BASE_DIR, "data", "osint_panel.db")
    backend_path = os.path.join(BASE_DIR, "backend", "osint_panel.db")
    data_exists = _database_file_exists(data_path)
    backend_exists = _database_file_exists(backend_path)

    if data_exists and backend_exists:
        data_people = _database_people_count(data_path)
        backend_people = _database_people_count(backend_path)
        if data_people == 0 and backend_people is not None and backend_people > 0:
            return backend_path
        return data_path
    if data_exists:
        return data_path
    if backend_exists:
        return backend_path
    return data_path


DB_PATH = _resolve_db_path()


def _ensure_data_dir():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    _ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Создаёт таблицы, если их нет. Вызывать при старте приложения."""
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_id TEXT NOT NULL,
                params_json TEXT NOT NULL,
                result_json TEXT,
                error_text TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_runs_tool_id ON runs(tool_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at)")
        run_columns = {row["name"] for row in conn.execute("PRAGMA table_info(runs)").fetchall()}
        if "investigation_id" not in run_columns:
            conn.execute("ALTER TABLE runs ADD COLUMN investigation_id TEXT")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_runs_investigation_created "
            "ON runs(investigation_id, created_at)"
        )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS instagram_tried (
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                tried_at TEXT DEFAULT (datetime('now')),
                UNIQUE(username, password)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_instagram_tried_username ON instagram_tried(username)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS instagram_found (
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                found_at TEXT DEFAULT (datetime('now')),
                UNIQUE(username, password)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_instagram_found_username ON instagram_found(username)")


def save_run(
    tool_id: str,
    params: dict[str, Any],
    result: Optional[dict] = None,
    error: Optional[str] = None,
    investigation_id: Optional[str] = None,
) -> int:
    """Сохраняет запуск и связывает его с активным расследованием, если оно задано."""
    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO runs (tool_id, params_json, result_json, error_text, investigation_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                tool_id,
                json.dumps(params, ensure_ascii=False),
                json.dumps(result, ensure_ascii=False) if result else None,
                error,
                investigation_id,
            ),
        )
        return cur.lastrowid or 0


def get_last_successful_run(tool_id: str) -> Optional[dict]:
    """Последний успешный запуск инструмента (без ошибки). Нужно для лимита 24ч."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, tool_id, created_at FROM runs WHERE tool_id = ? AND error_text IS NULL ORDER BY created_at DESC LIMIT 1",
            (tool_id,),
        ).fetchone()
        if not row:
            return None
        return {"id": row["id"], "tool_id": row["tool_id"], "created_at": row["created_at"]}


def get_instagram_tried_passwords(username: str) -> set[str]:
    """Пароли, уже пробовавшиеся для этого аккаунта (чтобы не повторять)."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT password FROM instagram_tried WHERE username = ?",
            (username.strip().lower(),),
        ).fetchall()
        return {r["password"] for r in rows}


def add_instagram_tried_passwords(username: str, passwords: list[str]) -> None:
    """Сохранить список паролей как уже пробованные для аккаунта."""
    if not passwords:
        return
    uname = username.strip().lower()
    with get_db() as conn:
        for pwd in passwords:
            if not pwd:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO instagram_tried (username, password) VALUES (?, ?)",
                (uname, pwd),
            )


def clear_instagram_tried_passwords(username: str) -> None:
    """Удалить все записи о проверенных паролях для аккаунта (чтобы можно было повторить перебор)."""
    if not username:
        return
    uname = username.strip().lower()
    with get_db() as conn:
        conn.execute("DELETE FROM instagram_tried WHERE username = ?", (uname,))


def get_instagram_tried_count(username: str) -> int:
    """Количество паролей, уже проверявшихся для этого аккаунта."""
    if not username:
        return 0
    uname = username.strip().lower()
    with get_db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM instagram_tried WHERE username = ?",
            (uname,),
        ).fetchone()
        return row["n"] if row else 0


def save_instagram_found(username: str, password: str) -> None:
    """Сохранить найденный пароль для аккаунта (успешный подбор)."""
    if not username or not password:
        return
    uname = username.strip().lower()
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO instagram_found (username, password) VALUES (?, ?)",
            (uname, password),
        )


def get_instagram_found_list(limit: int = 50) -> list[dict]:
    """Список найденных учёток (username, password, found_at) для отображения в панели."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username, password, found_at FROM instagram_found ORDER BY found_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"username": r["username"], "password": r["password"], "found_at": r["found_at"]} for r in rows]


def get_run_history(tool_id: Optional[str] = None, limit: int = 50, offset: int = 0) -> list[dict]:
    """История запусков. Если tool_id задан — только по этому инструменту."""
    with get_db() as conn:
        if tool_id:
            rows = conn.execute(
                "SELECT id, tool_id, params_json, result_json, error_text, created_at, investigation_id FROM runs WHERE tool_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (tool_id, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, tool_id, params_json, result_json, error_text, created_at, investigation_id FROM runs ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        items = []
        for r in rows:
            result = json.loads(r["result_json"]) if r["result_json"] else None
            result = result if isinstance(result, dict) else {}
            stats = result.get("stats") if isinstance(result.get("stats"), dict) else {}
            error = r["error_text"]
            if error or result.get("success") is False:
                status = "error"
            elif result.get("success") is True:
                status = "success"
            else:
                status = "unknown"

            duration_ms = stats.get("duration_ms")
            try:
                duration_ms = max(0, int(duration_ms)) if duration_ms is not None else None
            except (TypeError, ValueError):
                duration_ms = None

            result_count = stats.get("unique_urls")
            if result_count is None:
                result_count = stats.get("count")
            if result_count is None and isinstance(result.get("results"), (list, dict)):
                result_count = len(result["results"])
            try:
                result_count = max(0, int(result_count)) if result_count is not None else None
            except (TypeError, ValueError):
                result_count = None

            items.append({
                "id": r["id"],
                "tool_id": r["tool_id"],
                "params": json.loads(r["params_json"]) if r["params_json"] else {},
                "result": result or None,
                "error": error,
                "created_at": r["created_at"],
                "investigation_id": r["investigation_id"] if "investigation_id" in r.keys() else None,
                "status": status,
                "duration_ms": duration_ms,
                "result_count": result_count,
                "stats": {
                    key: stats.get(key)
                    for key in ("http_url_count", "unique_urls", "unique_hosts")
                    if stats.get(key) is not None
                },
            })
        return items


def delete_run(run_id: int) -> bool:
    """Удалить запись истории по id. Возвращает True если запись была удалена."""
    try:
        rid = int(run_id)
    except (TypeError, ValueError):
        return False
    with get_db() as conn:
        cur = conn.execute("DELETE FROM runs WHERE id = ?", (rid,))
        return (cur.rowcount or 0) > 0


def clear_runs(tool_id: Optional[str] = None) -> int:
    """Очистить историю. Если tool_id задан — только по этому инструменту. Возвращает число удалённых записей."""
    with get_db() as conn:
        if tool_id:
            cur = conn.execute("DELETE FROM runs WHERE tool_id = ?", (tool_id,))
        else:
            cur = conn.execute("DELETE FROM runs")
        return int(cur.rowcount or 0)
