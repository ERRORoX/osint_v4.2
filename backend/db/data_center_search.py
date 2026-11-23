"""Cross-table search for the local OSINT Data Center."""
from __future__ import annotations

import json
import re
from typing import Any

from .database import get_db


_SECRET_PARTS = ("password", "passwd", "secret", "token", "authorization", "cookie", "cvv", "cvc", "pin", "cardnumber", "pan", "imagebase64")


def _like(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _excerpt(value: Any, query: str, limit: int = 220) -> str:
    text = str(value or "").replace("\n", " ").replace("\r", " ")
    pos = text.casefold().find(query.casefold())
    if pos < 0:
        return text[:limit]
    start = max(0, pos - limit // 3)
    end = min(len(text), start + limit)
    prefix = "…" if start else ""
    suffix = "…" if end < len(text) else ""
    return prefix + text[start:end] + suffix


def _matched_fields(value: Any, query: str, path: str = "", found=None, depth: int = 0):
    if found is None:
        found = []
    if len(found) >= 12 or depth > 8:
        return found
    if isinstance(value, dict):
        for key, child in value.items():
            key_text = str(key)
            key_norm = key_text.casefold().replace("_", "").replace("-", "")
            if any(part in key_norm for part in _SECRET_PARTS):
                continue
            _matched_fields(child, query, f"{path}.{key_text}" if path else key_text, found, depth + 1)
            if len(found) >= 12:
                break
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value[:100]):
            _matched_fields(child, query, f"{path}[{index}]", found, depth + 1)
            if len(found) >= 12:
                break
    elif isinstance(value, str):
        if query.casefold() in value.casefold():
            found.append({"field": path or "value", "excerpt": _excerpt(value, query)})
    elif value is not None and query.casefold() in str(value).casefold():
        found.append({"field": path or "value", "excerpt": _excerpt(value, query)})
    return found


def _loads(value):
    try:
        return json.loads(value) if value else {}
    except (TypeError, ValueError):
        return {}


def _safe_preview(value, depth: int = 0):
    if depth > 8:
        return "[DEPTH_LIMIT]"
    if isinstance(value, dict):
        cleaned = {}
        for key, child in value.items():
            key_norm = re.sub(r"[^a-z0-9]", "", str(key).casefold())
            if any(part in key_norm for part in _SECRET_PARTS) or key_norm in {"image", "imagebytes", "rawimage"}:
                cleaned[str(key)] = "[REDACTED]"
            else:
                cleaned[str(key)] = _safe_preview(child, depth + 1)
        return cleaned
    if isinstance(value, (list, tuple)):
        return [_safe_preview(item, depth + 1) for item in value[:100]]
    if isinstance(value, str):
        return re.sub(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", "[MASKED_NUMBER]", value)[:2400]
    return value


def search_data_center(query: str, limit: int = 100) -> dict:
    """Search all saved runs, findings, attachments, cases and graph nodes."""
    query = str(query or "").strip()
    if len(query) < 2:
        raise ValueError("Введите не менее двух символов для поиска.")
    if len(query) > 120:
        raise ValueError("Запрос не должен превышать 120 символов.")
    try:
        limit = max(10, min(200, int(limit)))
    except (TypeError, ValueError):
        limit = 100

    pattern = _like(query)
    results = []
    totals = {"runs": 0, "findings": 0, "attachments": 0, "document_text": 0, "investigations": 0, "graph_nodes": 0}

    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS attachment_text_index (
                attachment_id TEXT PRIMARY KEY, investigation_id TEXT,
                extracted_text TEXT NOT NULL DEFAULT '', extractor TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending', error_text TEXT NOT NULL DEFAULT '',
                indexed_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)
        case_rows = conn.execute("SELECT id, name FROM investigations").fetchall()
        case_names = {row["id"]: row["name"] for row in case_rows}

        rows = conn.execute(
            """SELECT id, tool_id, params_json, result_json, error_text, created_at, investigation_id
               FROM runs
               WHERE tool_id LIKE ? ESCAPE '\\'
                  OR params_json LIKE ? ESCAPE '\\'
                  OR COALESCE(result_json, '') LIKE ? ESCAPE '\\'
                  OR COALESCE(error_text, '') LIKE ? ESCAPE '\\'
               ORDER BY created_at DESC LIMIT ?""",
            (pattern, pattern, pattern, pattern, limit),
        ).fetchall()
        for row in rows:
            params = _loads(row["params_json"])
            response = _loads(row["result_json"])
            matches = _matched_fields(params, query, "params")
            matches += _matched_fields(response, query, "result")
            if row["error_text"] and query.casefold() in row["error_text"].casefold():
                matches.append({"field": "error", "excerpt": _excerpt(row["error_text"], query)})
            if query.casefold() in str(row["tool_id"]).casefold():
                matches.insert(0, {"field": "tool_id", "excerpt": row["tool_id"]})
            results.append({
                "type": "run", "id": row["id"], "title": row["tool_id"],
                "value": matches[0]["excerpt"] if matches else row["tool_id"],
                "created_at": row["created_at"], "investigation_id": row["investigation_id"],
                "investigation_name": case_names.get(row["investigation_id"], "Без расследования"),
                "matches": matches[:12],
                "params_preview": json.dumps(_safe_preview(params), ensure_ascii=False)[:1800],
                "result_preview": json.dumps(_safe_preview(response), ensure_ascii=False)[:2400] if response else "",
                "error": _excerpt(row["error_text"], query) if row["error_text"] and query.casefold() in row["error_text"].casefold() else "",
            })
        totals["runs"] = len(rows)

        rows = conn.execute(
            """SELECT id, investigation_id, module_id, category, title, value, summary,
                      entity_type, entity_label, source_name, source_url, observed_at
               FROM intelligence_findings
               WHERE title LIKE ? ESCAPE '\\' OR value LIKE ? ESCAPE '\\'
                  OR summary LIKE ? ESCAPE '\\' OR entity_label LIKE ? ESCAPE '\\'
                  OR source_name LIKE ? ESCAPE '\\' OR module_id LIKE ? ESCAPE '\\'
               ORDER BY created_at DESC LIMIT ?""",
            (pattern, pattern, pattern, pattern, pattern, pattern, limit),
        ).fetchall()
        for row in rows:
            item = dict(row)
            item["type"] = "finding"
            item["investigation_name"] = case_names.get(row["investigation_id"], "Без расследования")
            item["matches"] = _matched_fields(item, query)
            results.append(item)
        totals["findings"] = len(rows)

        rows = conn.execute(
            """SELECT id, investigation_id, original_name, media_type, size_bytes,
                      sha256, source_tool, created_at
               FROM data_attachments
               WHERE original_name LIKE ? ESCAPE '\\' OR media_type LIKE ? ESCAPE '\\'
                  OR sha256 LIKE ? ESCAPE '\\' OR source_tool LIKE ? ESCAPE '\\'
               ORDER BY created_at DESC LIMIT ?""",
            (pattern, pattern, pattern, pattern, limit),
        ).fetchall()
        for row in rows:
            item = dict(row)
            item["type"] = "attachment"
            item["title"] = row["original_name"]
            item["value"] = row["sha256"]
            item["investigation_name"] = case_names.get(row["investigation_id"], "Без расследования")
            item["matches"] = _matched_fields(item, query)
            results.append(item)
        totals["attachments"] = len(rows)

        rows = conn.execute(
            """SELECT i.attachment_id, i.investigation_id, i.extracted_text, i.extractor, i.indexed_at,
                      a.original_name
               FROM attachment_text_index i
               LEFT JOIN data_attachments a ON a.id = i.attachment_id
               WHERE i.status = 'indexed' AND i.extracted_text LIKE ? ESCAPE '\\'
               ORDER BY i.indexed_at DESC LIMIT ?""",
            (pattern, limit),
        ).fetchall()
        for row in rows:
            excerpt = _excerpt(row["extracted_text"], query, 360)
            results.append({
                "type": "document_text", "id": row["attachment_id"],
                "title": "Текст файла: " + (row["original_name"] or row["attachment_id"]),
                "value": excerpt, "created_at": row["indexed_at"],
                "investigation_id": row["investigation_id"],
                "investigation_name": case_names.get(row["investigation_id"], "Без расследования"),
                "matches": [{"field": "extracted_text", "excerpt": excerpt}],
                "extractor": row["extractor"],
            })
        totals["document_text"] = len(rows)
        rows = conn.execute(
            "SELECT id, name, created_at, updated_at FROM investigations "
            "WHERE name LIKE ? ESCAPE '\\' ORDER BY updated_at DESC LIMIT ?",
            (pattern, limit),
        ).fetchall()
        for row in rows:
            results.append({
                "type": "investigation", "id": row["id"], "title": row["name"],
                "value": row["name"], "created_at": row["updated_at"],
                "investigation_id": row["id"], "investigation_name": row["name"],
                "matches": [{"field": "name", "excerpt": row["name"]}],
            })
        totals["investigations"] = len(rows)

        graph_rows = conn.execute(
            "SELECT investigation_id, graph_json, updated_at FROM investigation_graphs"
        ).fetchall()
        for row in graph_rows:
            graph = _loads(row["graph_json"])
            nodes = graph.get("nodes", []) if isinstance(graph, dict) else []
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                matches = _matched_fields({
                    "label": node.get("label"),
                    "type": node.get("type"),
                    "details": node.get("details"),
                    "provenance": node.get("provenance"),
                }, query)
                if not matches:
                    continue
                results.append({
                    "type": "graph_node", "id": node.get("id"),
                    "title": node.get("label") or node.get("id") or "Узел графа",
                    "value": node.get("details") or node.get("type") or "",
                    "created_at": row["updated_at"],
                    "investigation_id": row["investigation_id"],
                    "investigation_name": case_names.get(row["investigation_id"], "Без расследования"),
                    "matches": matches,
                })
                totals["graph_nodes"] += 1
                if len(results) >= limit * 3:
                    break
            if len(results) >= limit * 3:
                break

    order = {"finding": 0, "graph_node": 1, "run": 2, "attachment": 3, "investigation": 4}
    results.sort(key=lambda item: (str(item.get("created_at") or ""), order.get(item["type"], 9)), reverse=True)
    results = results[:limit]
    return {
        "success": True, "query": query, "count": len(results),
        "totals": totals, "results": results,
    }
