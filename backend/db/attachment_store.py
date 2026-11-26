"""Local attachment storage for investigation source files.

Binary files live outside SQLite. The database stores only metadata, SHA-256,
and the generated storage name. The upload API accepts a small allowlist of
common evidence formats and never trusts a client-supplied filesystem path.
"""
import hashlib
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .database import DB_PATH, get_db
from .storage_paths import (
    UPLOADS_DIR, LEGACY_EVIDENCE_DIRS, ensure_storage_dirs,
)

# All new attachments go to one canonical folder, independent of which legacy
# database file was selected. Older evidence directories remain read-only fallbacks.
STORAGE_DIR = UPLOADS_DIR
LEGACY_STORAGE_DIRS = tuple(Path(path) for path in LEGACY_EVIDENCE_DIRS)
MAX_FILE_BYTES = 25 * 1024 * 1024
_ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".heic",
    ".mp3", ".ogg", ".wav", ".m4a", ".aac", ".opus", ".flac", ".mp4", ".avi", ".mkv", ".mov", ".wmv", ".m4v", ".webm",
    ".pdf", ".txt", ".csv", ".json", ".html", ".xml",
    ".eml", ".log", ".md", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp",
}
_ID_RE = re.compile(r"^[a-f0-9]{32}$")


def _ensure(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS data_attachments (
            id TEXT PRIMARY KEY,
            investigation_id TEXT,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL UNIQUE,
            media_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            source_tool TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            parent_attachment_id TEXT,
            relationship_type TEXT NOT NULL DEFAULT 'source'
        )
    """)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(data_attachments)")}
    if "parent_attachment_id" not in columns:
        conn.execute("ALTER TABLE data_attachments ADD COLUMN parent_attachment_id TEXT")
    if "relationship_type" not in columns:
        conn.execute("ALTER TABLE data_attachments ADD COLUMN relationship_type TEXT NOT NULL DEFAULT 'source'")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_data_attachments_case "
        "ON data_attachments(investigation_id, created_at DESC)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_data_attachments_parent "
        "ON data_attachments(parent_attachment_id, created_at DESC)"
    )


def _safe_name(value):
    name = Path(str(value or "file").replace("\\", "/")).name
    name = re.sub(r"[^a-zA-Z0-9А-Яа-яЁё._ -]", "_", name).strip(" .")
    return (name or "file")[:180]


def _validate_content(data, extension, max_bytes=MAX_FILE_BYTES):
    if not data:
        raise ValueError("Файл пуст.")
    if len(data) > max_bytes:
        raise ValueError(f"Максимальный размер файла — {max_bytes // (1024 * 1024)} МБ.")
    if extension not in _ALLOWED_EXTENSIONS:
        raise ValueError("Этот формат файла не поддерживается.")
    signatures = {
        ".jpg": data.startswith(b"\xff\xd8\xff"),
        ".jpeg": data.startswith(b"\xff\xd8\xff"),
        ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        ".gif": data.startswith((b"GIF87a", b"GIF89a")),
        ".webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
        ".bmp": data.startswith(b"BM"),
        ".mp3": data.startswith(b"ID3") or data.startswith(b"\xff\xfb"),
        ".wav": data.startswith(b"RIFF") and data[8:12] == b"WAVE",
        ".mp4": len(data) >= 12 and data[4:8] == b"ftyp",
        ".m4a": len(data) >= 12 and data[4:8] == b"ftyp",
        ".m4v": len(data) >= 12 and data[4:8] == b"ftyp",
        ".pdf": data.startswith(b"%PDF-"),
        ".docx": data.startswith(bytes.fromhex("504b0304")),
        ".xlsx": data.startswith(bytes.fromhex("504b0304")),
        ".pptx": data.startswith(bytes.fromhex("504b0304")),
        ".odt": data.startswith(bytes.fromhex("504b0304")),
        ".ods": data.startswith(bytes.fromhex("504b0304")),
        ".odp": data.startswith(bytes.fromhex("504b0304")),
    }
    if extension in signatures and not signatures[extension]:
        raise ValueError("Содержимое файла не соответствует его расширению.")
    return True


def save_attachment_bytes(content, filename, investigation_id=None, source_tool="",
                          parent_attachment_id=None, relationship_type="source", allow_large=False):
    if not isinstance(content, (bytes, bytearray)):
        raise ValueError("Содержимое файла должно быть двоичными данными.")
    original_name = _safe_name(filename)
    extension = Path(original_name).suffix.lower()
    _validate_content(content, extension, 100 * 1024 * 1024 if allow_large else MAX_FILE_BYTES)

    item_id = uuid.uuid4().hex
    stored_name = item_id + extension
    digest = hashlib.sha256(content).hexdigest()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    media_type = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp", ".heic": "image/heic",
        ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav",
        ".m4a": "audio/mp4", ".aac": "audio/aac", ".opus": "audio/opus",
        ".flac": "audio/flac", ".mp4": "video/mp4", ".avi": "video/x-msvideo",
        ".mkv": "video/x-matroska", ".mov": "video/quicktime", ".wmv": "video/x-ms-wmv", ".m4v": "video/x-m4v", ".webm": "video/webm",
        ".pdf": "application/pdf", ".json": "application/json",
        ".html": "text/html", ".xml": "application/xml",
        ".csv": "text/csv", ".txt": "text/plain", ".md": "text/markdown",
        ".eml": "message/rfc822", ".log": "text/plain",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".odt": "application/vnd.oasis.opendocument.text",
        ".ods": "application/vnd.oasis.opendocument.spreadsheet",
        ".odp": "application/vnd.oasis.opendocument.presentation",
    }.get(extension, "application/octet-stream")

    # Reuse the existing local evidence file when the same bytes are analysed
    # repeatedly in the same investigation (for example EXIF, OCR and QR checks).
    with get_db() as conn:
        _ensure(conn)
        if investigation_id:
            exists = conn.execute(
                "SELECT id, original_name, media_type, size_bytes, sha256, source_tool, created_at, "
                "parent_attachment_id, relationship_type FROM data_attachments "
                "WHERE sha256 = ? AND investigation_id = ? LIMIT 1",
                (digest, investigation_id),
            ).fetchone()
        else:
            exists = conn.execute(
                "SELECT id, original_name, media_type, size_bytes, sha256, source_tool, created_at, "
                "parent_attachment_id, relationship_type FROM data_attachments "
                "WHERE sha256 = ? AND investigation_id IS NULL LIMIT 1",
                (digest,),
            ).fetchone()
        if exists:
            item = dict(exists)
            item["investigation_id"] = investigation_id
            try:
                from .document_indexer import index_attachment
                index_attachment(item["id"])
            except Exception:
                pass
            return item

    ensure_storage_dirs()
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    target = STORAGE_DIR / stored_name
    with open(target, "xb") as stream:
        stream.write(content)

    try:
        with get_db() as conn:
            _ensure(conn)
            if investigation_id:
                exists = conn.execute(
                    "SELECT id FROM investigations WHERE id = ?", (investigation_id,)
                ).fetchone()
                if not exists:
                    raise ValueError("Расследование не найдено.")
            conn.execute("""
                INSERT INTO data_attachments
                (id, investigation_id, original_name, stored_name, media_type,
                 size_bytes, sha256, source_tool, created_at, parent_attachment_id, relationship_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_id, investigation_id, original_name, stored_name, media_type,
                len(content), digest, str(source_tool or "")[:100], now,
                parent_attachment_id, str(relationship_type or "source")[:24],
            ))
    except Exception:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    try:
        from .document_indexer import index_attachment
        index_attachment(item_id)
    except Exception:
        # Evidence capture must still succeed if an optional extractor is unavailable.
        pass

    return {
        "id": item_id, "investigation_id": investigation_id,
        "original_name": original_name, "media_type": media_type,
        "size_bytes": len(content), "sha256": digest,
        "source_tool": str(source_tool or "")[:100], "created_at": now,
    }


def list_attachments(investigation_id=None, limit=500):
    limit = max(1, min(1000, int(limit or 500)))
    with get_db() as conn:
        _ensure(conn)
        investigation_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(investigations)").fetchall()
        }
        if "name" in investigation_columns:
            investigation_select = "i.name AS investigation_name"
            investigation_join = "LEFT JOIN investigations i ON i.id = a.investigation_id"
        else:
            investigation_select = "NULL AS investigation_name"
            investigation_join = ""
        query = f"""
            SELECT a.id, a.investigation_id, {investigation_select},
                   a.original_name, a.media_type, a.size_bytes, a.sha256,
                   a.source_tool, a.created_at, a.parent_attachment_id,
                   a.relationship_type
            FROM data_attachments a
            {investigation_join}
        """
        if investigation_id:
            rows = conn.execute(
                query + " WHERE a.investigation_id = ? ORDER BY a.created_at DESC LIMIT ?",
                (investigation_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                query + " ORDER BY a.created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return {"items": [dict(row) for row in rows], "count": len(rows)}

def get_attachment(item_id):
    if not _ID_RE.fullmatch(str(item_id or "")):
        raise ValueError("Некорректный идентификатор файла.")
    with get_db() as conn:
        _ensure(conn)
        row = conn.execute("SELECT * FROM data_attachments WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise ValueError("Файл не найден.")
        item = dict(row)
    storage_roots = [STORAGE_DIR]
    for legacy_root in LEGACY_STORAGE_DIRS:
        if legacy_root.resolve() != STORAGE_DIR.resolve():
            storage_roots.append(legacy_root)

    target = None
    for storage_root in storage_roots:
        candidate = (storage_root / item["stored_name"]).resolve()
        if candidate.parent == storage_root.resolve() and candidate.is_file():
            target = candidate
            break
    if target is None:
        raise ValueError("Файл отсутствует в локальном хранилище.")
    item["path"] = str(target)
    return item


def delete_attachment(item_id, investigation_id=None):
    item = get_attachment(item_id)
    if investigation_id and item.get("investigation_id") != investigation_id:
        raise ValueError("Файл не найден в текущем расследовании.")
    with get_db() as conn:
        _ensure(conn)
        conn.execute("DELETE FROM data_attachments WHERE id = ?", (item_id,))
    try:
        Path(item["path"]).unlink(missing_ok=True)
    except OSError:
        pass
    return {"deleted": True, "id": item_id}


def delete_attachments_for_investigation(investigation_id):
    """Remove file metadata and local files when their parent case is deleted."""
    with get_db() as conn:
        _ensure(conn)
        rows = conn.execute(
            "SELECT id, stored_name FROM data_attachments WHERE investigation_id = ?",
            (investigation_id,),
        ).fetchall()
        conn.execute(
            "DELETE FROM data_attachments WHERE investigation_id = ?",
            (investigation_id,),
        )
    removed = 0
    roots = [STORAGE_DIR, *LEGACY_STORAGE_DIRS]
    for row in rows:
        for storage_root in roots:
            root = storage_root.resolve()
            target = (storage_root / row["stored_name"]).resolve()
            if target.parent != root:
                continue
            try:
                if target.is_file():
                    target.unlink()
                    removed += 1
                break
            except OSError:
                break
    return removed
