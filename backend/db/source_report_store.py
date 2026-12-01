"""Privacy-minimised registry for breach/source report metadata.

Only source and dataset metadata is stored. Raw records, identifiers, contact
values, credentials, government IDs, and health information are never accepted.
"""
import json
import re
import uuid
from datetime import datetime, timezone

from .database import get_db

_ALLOWED_IDENTIFIER_TYPES = {
    "email", "phone", "username", "name", "location", "unknown"
}
_MAX_DATASETS = 30


def _clean(value, limit):
    return str(value or "").strip()[:limit]


def _ensure(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS source_reports (
            id TEXT PRIMARY KEY,
            source_name TEXT NOT NULL,
            report_title TEXT NOT NULL,
            reported_record_count INTEGER NOT NULL DEFAULT 0,
            reported_dataset_count INTEGER NOT NULL DEFAULT 0,
            datasets_json TEXT NOT NULL DEFAULT '[]',
            identifier_types_json TEXT NOT NULL DEFAULT '[]',
            status TEXT NOT NULL DEFAULT 'unverified',
            privacy_note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_source_reports_created ON source_reports(created_at DESC)")


def _normalise_payload(data):
    if not isinstance(data, dict):
        raise ValueError("Ожидается JSON-объект.")
    source_name = _clean(data.get("source_name"), 100)
    report_title = _clean(data.get("report_title"), 200)
    if not source_name or not report_title:
        raise ValueError("Укажите источник и название отчёта.")
    try:
        record_count = int(data.get("reported_record_count", 0))
        dataset_count = int(data.get("reported_dataset_count", 0))
    except (TypeError, ValueError):
        raise ValueError("Количество записей и наборов должно быть целым числом.")
    if not 0 <= record_count <= 100_000_000 or not 0 <= dataset_count <= 10000:
        raise ValueError("Количество выходит за допустимые пределы.")
    datasets = data.get("datasets", [])
    if not isinstance(datasets, list) or len(datasets) > _MAX_DATASETS:
        raise ValueError("Список наборов данных имеет неверный формат.")
    clean_datasets = []
    for item in datasets:
        if not isinstance(item, dict):
            raise ValueError("Каждый набор данных должен быть объектом.")
        name = _clean(item.get("name"), 100)
        year = _clean(item.get("year"), 4)
        if not name or (year and not re.fullmatch(r"20[0-9]{2}", year)):
            raise ValueError("Укажите название набора и корректный год.")
        clean_datasets.append({"name": name, "year": year})
    identifier_types = data.get("identifier_types", [])
    if not isinstance(identifier_types, list):
        raise ValueError("Типы идентификаторов должны быть списком.")
    clean_types = sorted({_clean(x, 30).lower() for x in identifier_types})
    if any(x not in _ALLOWED_IDENTIFIER_TYPES for x in clean_types):
        raise ValueError("Переданы недопустимые типы идентификаторов.")
    # Values from the export are deliberately not part of this schema.
    return {
        "source_name": source_name,
        "report_title": report_title,
        "reported_record_count": record_count,
        "reported_dataset_count": dataset_count,
        "datasets": clean_datasets,
        "identifier_types": clean_types,
        "status": "unverified",
        "privacy_note": "Сохранены только метаданные отчёта. Содержимое записей и значения идентификаторов не импортировались.",
    }


def create_source_report(data):
    item = _normalise_payload(data)
    item_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db() as conn:
        _ensure(conn)
        conn.execute("""
            INSERT INTO source_reports (
                id, source_name, report_title, reported_record_count,
                reported_dataset_count, datasets_json, identifier_types_json,
                status, privacy_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item_id, item["source_name"], item["report_title"],
            item["reported_record_count"], item["reported_dataset_count"],
            json.dumps(item["datasets"], ensure_ascii=False),
            json.dumps(item["identifier_types"], ensure_ascii=False),
            item["status"], item["privacy_note"], now,
        ))
    return {"id": item_id, **item, "created_at": now}


def list_source_reports(limit=100):
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        limit = 100
    with get_db() as conn:
        _ensure(conn)
        rows = conn.execute(
            "SELECT * FROM source_reports ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        item["datasets"] = json.loads(item.pop("datasets_json") or "[]")
        item["identifier_types"] = json.loads(item.pop("identifier_types_json") or "[]")
        items.append(item)
    return {"items": items, "count": len(items)}
