"""GitHub-backed SQLite synchronization using per-device snapshots.

Snapshots are plain gzip-compressed SQLite backups in .osint-sync/. Each device
keeps a stable ID outside Git; snapshots from different devices never overwrite
one another. Rows are merged by primary key, with collision remapping for
integer IDs and foreign keys. This module never replaces the local database.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import tarfile
import tempfile
import uuid
from pathlib import PurePosixPath
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "osint_panel.db"
SYNC_DIR = ROOT / ".osint-sync"
DEVICE_ID_PATH = ROOT / "data" / "sync" / "device_id"
BACKUP_DIR = ROOT / "data" / "backups" / "sync"


def _device_id() -> str:
    DEVICE_ID_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        value = DEVICE_ID_PATH.read_text(encoding="ascii").strip()
        if len(value) == 32 and all(ch in "0123456789abcdef" for ch in value):
            return value
    except OSError:
        pass
    value = uuid.uuid4().hex
    temporary = DEVICE_ID_PATH.with_suffix(".tmp")
    temporary.write_text(value, encoding="ascii")
    temporary.replace(DEVICE_ID_PATH)
    return value


def _backup_database(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(source), timeout=30) as src:
        with sqlite3.connect(str(destination), timeout=30) as dst:
            src.backup(dst)
            result = dst.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise RuntimeError("Проверка резервной копии SQLite не пройдена.")


def create_device_snapshot() -> Path | None:
    """Write an atomic compressed SQLite backup for this device."""
    if not DB_PATH.is_file():
        return None
    SYNC_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="osint-sync-") as temp_dir:
        raw = Path(temp_dir) / "database.sqlite"
        _backup_database(DB_PATH, raw)
        target = SYNC_DIR / (_device_id() + ".sqlite.gz")
        temporary = target.with_suffix(target.suffix + ".tmp")
        with raw.open("rb") as src, gzip.open(temporary, "wb", compresslevel=6) as dst:
            shutil.copyfileobj(src, dst)
        temporary.replace(target)
    return target


def _tables(connection: sqlite3.Connection) -> list[str]:
    return [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )]


def _columns(connection: sqlite3.Connection, table: str) -> list[str]:
    return [row[1] for row in connection.execute('PRAGMA table_info("' + table.replace('"', '""') + '")')]


def _primary_key(connection: sqlite3.Connection, table: str) -> list[str]:
    info = connection.execute('PRAGMA table_info("' + table.replace('"', '""') + '")').fetchall()
    return [row[1] for row in sorted((row for row in info if row[5]), key=lambda row: row[5])]


def _foreign_keys(connection: sqlite3.Connection, table: str) -> list[tuple[str, str, str]]:
    rows = connection.execute('PRAGMA foreign_key_list("' + table.replace('"', '""') + '")').fetchall()
    return [(row[3], row[2], row[4]) for row in rows]


def _ordered_tables(source: sqlite3.Connection, names: list[str]) -> list[str]:
    remaining = set(names)
    ordered: list[str] = []
    while remaining:
        ready = sorted(
            name for name in remaining
            if not any(parent in remaining and parent != name for _, parent, _ in _foreign_keys(source, name))
        )
        if not ready:
            ready = [sorted(remaining)[0]]
        for name in ready:
            ordered.append(name)
            remaining.remove(name)
    return ordered


def _row_dict(cursor: sqlite3.Cursor, row: tuple) -> dict:
    return {description[0]: value for description, value in zip(cursor.description, row)}


def _row_stamp(row: dict) -> str:
    return str(row.get("updated_at") or row.get("modified_at") or row.get("created_at") or "")


def _same_entity(local: dict, remote: dict, pk: list[str]) -> bool:
    if local == remote:
        return True
    # Guard against two devices independently allocating the same integer ID
    # within the same second. Stable identity fields must agree when present.
    for field in ("full_name", "username", "normalized_value", "tool_id"):
        left, right = local.get(field), remote.get(field)
        if left not in (None, "") and right not in (None, "") and str(left).casefold() != str(right).casefold():
            return False
    if "created_at" in local and "created_at" in remote:
        left, right = str(local.get("created_at") or ""), str(remote.get("created_at") or "")
        if left and right:
            return left == right
    return False


def _stable_json(row: dict) -> str:
    return json.dumps(row, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))


def _merge_one_snapshot(target: sqlite3.Connection, source_path: Path) -> dict:
    counts = {"inserted": 0, "updated": 0, "preserved_collisions": 0, "skipped": 0}
    with sqlite3.connect("file:" + str(source_path) + "?mode=ro", uri=True, timeout=30) as source:
        source.row_factory = sqlite3.Row
        check = source.execute("PRAGMA integrity_check").fetchone()
        if not check or check[0] != "ok":
            raise RuntimeError("Повреждён снимок синхронизации: " + source_path.name)
        target_tables = set(_tables(target))
        source_tables = [name for name in _tables(source) if name in target_tables]
        id_maps: dict[str, dict[object, object]] = {}
        target.execute("PRAGMA defer_foreign_keys=ON")

        for table in _ordered_tables(source, source_tables):
            source_columns = _columns(source, table)
            target_columns = set(_columns(target, table))
            common = [name for name in source_columns if name in target_columns]
            pk = [name for name in _primary_key(source, table) if name in common]
            if not common:
                continue
            quoted = ", ".join('"' + name.replace('"', '""') + '"' for name in common)
            cursor = source.execute('SELECT ' + quoted + ' FROM "' + table.replace('"', '""') + '"')
            table_map: dict[object, object] = id_maps.setdefault(table, {})
            for values in cursor.fetchall():
                incoming = _row_dict(cursor, tuple(values))
                for fk_column, parent_table, parent_column in _foreign_keys(source, table):
                    parent_map = id_maps.get(parent_table, {})
                    if fk_column in incoming and incoming[fk_column] in parent_map:
                        incoming[fk_column] = parent_map[incoming[fk_column]]

                if not pk:
                    predicates = " AND ".join('"' + name.replace('"', '""') + '" IS ?' for name in common)
                    duplicate = target.execute(
                        'SELECT 1 FROM "' + table.replace('"', '""') + '" WHERE ' + predicates + ' LIMIT 1',
                        tuple(incoming[name] for name in common)
                    ).fetchone()
                    if duplicate:
                        counts["skipped"] += 1
                        continue

                if len(pk) == 1 and pk[0] in incoming:
                    key = incoming[pk[0]]
                    existing_row = target.execute(
                        'SELECT ' + quoted + ' FROM "' + table.replace('"', '""') + '" WHERE "' +
                        pk[0].replace('"', '""') + '"=?', (key,)
                    ).fetchone()
                    if existing_row is not None:
                        local = dict(zip(common, existing_row))
                        if _same_entity(local, incoming, pk):
                            if _row_stamp(incoming) > _row_stamp(local) or (
                                _row_stamp(incoming) == _row_stamp(local) and _stable_json(incoming) > _stable_json(local)
                            ):
                                assignments = ", ".join('"' + col.replace('"', '""') + '"=?' for col in common if col not in pk)
                                update_values = [incoming[col] for col in common if col not in pk]
                                if assignments:
                                    target.execute(
                                        'UPDATE "' + table.replace('"', '""') + '" SET ' + assignments +
                                        ' WHERE "' + pk[0].replace('"', '""') + '"=?',
                                        (*update_values, key)
                                    )
                                    counts["updated"] += 1
                            else:
                                counts["skipped"] += 1
                            continue
                        # Same integer key, different logical row: allocate a fresh key
                        # and remap references in dependent tables from this snapshot.
                        declared = next((r[2].upper() for r in source.execute(
                            'PRAGMA table_info("' + table.replace('"', '""') + '")'
                        ) if r[1] == pk[0]), "")
                        if "INT" in declared:
                            new_key = target.execute(
                                'SELECT COALESCE(MAX("' + pk[0].replace('"', '""') + '"),0)+1 FROM "' +
                                table.replace('"', '""') + '"'
                            ).fetchone()[0]
                            table_map[key] = new_key
                            incoming[pk[0]] = new_key
                            counts["preserved_collisions"] += 1
                        else:
                            counts["skipped"] += 1
                            continue
                    elif key in table_map:
                        incoming[pk[0]] = table_map[key]

                names = list(incoming)
                insert_cols = ", ".join('"' + name.replace('"', '""') + '"' for name in names)
                placeholders = ", ".join("?" for _ in names)
                try:
                    target.execute(
                        'INSERT OR IGNORE INTO "' + table.replace('"', '""') + '" (' + insert_cols +
                        ') VALUES (' + placeholders + ')',
                        tuple(incoming[name] for name in names)
                    )
                    if target.execute("SELECT changes()").fetchone()[0]:
                        counts["inserted"] += 1
                    else:
                        counts["skipped"] += 1
                except sqlite3.IntegrityError:
                    counts["skipped"] += 1
        target.commit()
    return counts


def merge_repository_snapshots() -> dict:
    """Merge every other device snapshot into the local DB; never replace local rows."""
    if not DB_PATH.is_file() or not SYNC_DIR.is_dir():
        return {"snapshots": 0, "inserted": 0, "updated": 0, "preserved_collisions": 0, "skipped": 0}
    own = _device_id() + ".sqlite.gz"
    snapshots = sorted(path for path in SYNC_DIR.glob("*.sqlite.gz") if path.name != own)
    if not snapshots:
        return {"snapshots": 0, "inserted": 0, "updated": 0, "preserved_collisions": 0, "skipped": 0}

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    backup = BACKUP_DIR / ("before-merge-" + stamp + ".sqlite")
    _backup_database(DB_PATH, backup)
    totals = {"snapshots": 0, "inserted": 0, "updated": 0, "preserved_collisions": 0, "skipped": 0}
    with tempfile.TemporaryDirectory(prefix="osint-sync-import-") as temp_dir:
        for index, snapshot in enumerate(snapshots):
            raw = Path(temp_dir) / ("snapshot-" + str(index) + ".sqlite")
            with gzip.open(snapshot, "rb") as src, raw.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            with sqlite3.connect(str(DB_PATH), timeout=60) as target:
                target.execute("PRAGMA foreign_keys=ON")
                result = _merge_one_snapshot(target, raw)
            totals["snapshots"] += 1
            for key in ("inserted", "updated", "preserved_collisions", "skipped"):
                totals[key] += result[key]
    return totals


def sync_from_repository() -> dict:
    """Merge downloaded database and media snapshots after a Git pull."""
    database = merge_repository_snapshots()
    media = merge_repository_media_snapshots()
    return {**database, "media_sync": media}


# Binary PeopleDB uploads are stored outside SQLite. Keep their snapshots beside
# the per-device database snapshots so a pull restores both metadata and bytes.
MEDIA_SYNC_SUFFIX = ".media.tar.gz"
MEDIA_SYNC_ROOTS = (
    "data/uploads",
    "data/evidence_files",
    "backend/evidence_files",
    "БАЗА ЛЮДЕЙ/data/uploads",
)
MAX_MEDIA_ARCHIVE_BYTES = 90 * 1024 * 1024


def _media_source_paths():
    for relative_root in MEDIA_SYNC_ROOTS:
        root = ROOT / relative_root
        if not root.is_dir():
            continue
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
            for name in files:
                path = Path(current) / name
                if path.is_file() and not path.is_symlink():
                    yield path


def create_device_media_snapshot() -> Path | None:
    """Create an atomic archive of local media without changing source files."""
    files = list(_media_source_paths())
    if not files:
        return None
    SYNC_DIR.mkdir(parents=True, exist_ok=True)
    target = SYNC_DIR / (_device_id() + MEDIA_SYNC_SUFFIX)
    temporary = target.with_name(target.name + ".tmp")
    try:
        with tarfile.open(temporary, "w:gz") as archive:
            for path in files:
                archive.add(path, arcname=path.relative_to(ROOT).as_posix(), recursive=False)
        if temporary.stat().st_size > MAX_MEDIA_ARCHIVE_BYTES:
            raise RuntimeError(
                "Архив медиа превышает лимит GitHub 90 МБ. Файлы на устройстве сохранены; "
                "нужно разбить архив на части перед синхронизацией."
            )
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def _media_member_target(member_name: str) -> Path | None:
    relative = PurePosixPath(str(member_name or ""))
    if relative.is_absolute() or not relative.parts or any(part in ("", ".", "..") for part in relative.parts):
        return None
    normalized = relative.as_posix()
    if not any(normalized == root or normalized.startswith(root + "/") for root in MEDIA_SYNC_ROOTS):
        return None
    target = ROOT.joinpath(*relative.parts)
    try:
        target.resolve().relative_to(ROOT.resolve())
    except (OSError, ValueError):
        return None
    return target


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _merge_one_media_archive(archive_path: Path) -> dict:
    counts = {"inserted": 0, "skipped": 0, "conflicts": 0}
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive:
            # Never extract links, devices, directories, or paths outside known upload roots.
            if not member.isfile() or member.issym() or member.islnk():
                continue
            target = _media_member_target(member.name)
            if target is None:
                continue
            if target.is_file():
                try:
                    source = archive.extractfile(member)
                    if source is None:
                        counts["skipped"] += 1
                        continue
                    digest = hashlib.sha256()
                    with source:
                        for chunk in iter(lambda: source.read(1024 * 1024), b""):
                            digest.update(chunk)
                    if digest.hexdigest() == _sha256_file(target):
                        counts["skipped"] += 1
                    else:
                        # Keep the existing local file; never silently overwrite a collision.
                        counts["conflicts"] += 1
                except OSError:
                    counts["skipped"] += 1
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                counts["skipped"] += 1
                continue
            temporary = target.with_name(target.name + ".sync-tmp-" + uuid.uuid4().hex)
            try:
                with source, temporary.open("xb") as output:
                    shutil.copyfileobj(source, output)
                if temporary.stat().st_size != member.size:
                    raise RuntimeError("Размер медиафайла в архиве не совпадает: " + member.name)
                temporary.replace(target)
                counts["inserted"] += 1
            finally:
                temporary.unlink(missing_ok=True)
    return counts


def merge_repository_media_snapshots() -> dict:
    """Restore missing media files from other devices; never overwrite local files."""
    empty = {"snapshots": 0, "inserted": 0, "skipped": 0, "conflicts": 0}
    if not SYNC_DIR.is_dir():
        return empty
    own = _device_id() + MEDIA_SYNC_SUFFIX
    snapshots = sorted(SYNC_DIR.glob("*" + MEDIA_SYNC_SUFFIX))
    snapshots = [path for path in snapshots if path.name != own and not path.name.endswith(".tmp")]
    totals = dict(empty)
    for snapshot in snapshots:
        result = _merge_one_media_archive(snapshot)
        totals["snapshots"] += 1
        for key in ("inserted", "skipped", "conflicts"):
            totals[key] += result[key]
    return totals
