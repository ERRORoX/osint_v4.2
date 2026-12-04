"""Persistent relationship graph storage backed by the panel's SQLite database."""
import json
import hashlib
import re
from urllib.parse import urlparse
from datetime import datetime, timezone

from .database import get_db

_ALLOWED_TYPES = {"person", "domain", "ip", "email", "organization", "phone", "account", "location"}
_ID_RE = re.compile(r"^[a-zA-Z0-9:_-]{1,80}$")
_MAX_NODES = 1000
_MAX_EDGES = 3000


def _ensure_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS relationship_graph (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            graph_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS investigations (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS investigation_graphs (
            investigation_id TEXT PRIMARY KEY REFERENCES investigations(id) ON DELETE CASCADE,
            graph_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS graph_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
            captured_at TEXT NOT NULL,
            graph_json TEXT NOT NULL,
            fingerprint TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_graph_snapshots_investigation
        ON graph_snapshots(investigation_id, id DESC)
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS investigation_notes (
            id TEXT PRIMARY KEY,
            investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS investigation_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            active_investigation_id TEXT
        )
    """)
    # Migrate the legacy single graph into a named investigation once.
    count = conn.execute("SELECT COUNT(*) AS total FROM investigations").fetchone()["total"]
    if not count:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        legacy = conn.execute(
            "SELECT graph_json, updated_at FROM relationship_graph WHERE id = 1"
        ).fetchone()
        import uuid
        investigation_id = uuid.uuid4().hex
        conn.execute(
            "INSERT INTO investigations (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (investigation_id, "Моё расследование", now, now),
        )
        graph_json = legacy["graph_json"] if legacy else json.dumps({"nodes": [], "edges": []})
        graph_updated = legacy["updated_at"] if legacy else now
        conn.execute(
            "INSERT INTO investigation_graphs (investigation_id, graph_json, updated_at) VALUES (?, ?, ?)",
            (investigation_id, graph_json, graph_updated),
        )
        conn.execute(
            "INSERT INTO investigation_settings (id, active_investigation_id) VALUES (1, ?)"
            " ON CONFLICT(id) DO UPDATE SET active_investigation_id = excluded.active_investigation_id",
            (investigation_id,),
        )
    else:
        # Recover legacy graph data if an earlier interrupted migration created
        # an empty investigation before copying the original graph.
        legacy = conn.execute(
            "SELECT graph_json, updated_at FROM relationship_graph WHERE id = 1"
        ).fetchone()
        if legacy:
            try:
                legacy_graph = json.loads(legacy["graph_json"])
            except (TypeError, ValueError):
                legacy_graph = {}
            legacy_has_data = bool(legacy_graph.get("nodes") or legacy_graph.get("edges")) if isinstance(legacy_graph, dict) else False
            existing_count = conn.execute(
                "SELECT COUNT(*) AS total FROM investigation_graphs"
            ).fetchone()["total"]
            if legacy_has_data and not existing_count:
                target = conn.execute(
                    "SELECT id FROM investigations ORDER BY created_at, id LIMIT 1"
                ).fetchone()
                if target:
                    conn.execute(
                        "INSERT INTO investigation_graphs (investigation_id, graph_json, updated_at) VALUES (?, ?, ?)",
                        (target["id"], legacy["graph_json"], legacy["updated_at"]),
                    )
        active = conn.execute(
            "SELECT active_investigation_id FROM investigation_settings WHERE id = 1"
        ).fetchone()
        if not active or not active["active_investigation_id"]:
            first = conn.execute("SELECT id FROM investigations ORDER BY created_at, id LIMIT 1").fetchone()
            if first:
                conn.execute(
                    "INSERT INTO investigation_settings (id, active_investigation_id) VALUES (1, ?)"
                    " ON CONFLICT(id) DO UPDATE SET active_investigation_id = excluded.active_investigation_id",
                    (first["id"],),
                )
        conn.execute("""
            INSERT OR IGNORE INTO investigation_graphs (investigation_id, graph_json, updated_at)
            SELECT id, ?, updated_at FROM investigations
        """, (json.dumps({"nodes": [], "edges": []}),))

    # Seed a baseline for pre-existing investigations so the first new scan
    # can be compared immediately after upgrading this version.
    existing_graphs = conn.execute(
        """SELECT g.investigation_id, g.graph_json, g.updated_at
           FROM investigation_graphs g
           WHERE NOT EXISTS (
               SELECT 1 FROM graph_snapshots s WHERE s.investigation_id = g.investigation_id
           )"""
    ).fetchall()
    for row in existing_graphs:
        try:
            graph = json.loads(row["graph_json"])
        except (TypeError, ValueError):
            graph = {"nodes": [], "edges": []}
        if isinstance(graph, dict) and (graph.get("nodes") or graph.get("edges")):
            _capture_graph_snapshot(
                conn, graph, row["investigation_id"],
                row["updated_at"] or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )


def _active_investigation_id(conn):
    _ensure_table(conn)
    row = conn.execute(
        "SELECT active_investigation_id FROM investigation_settings WHERE id = 1"
    ).fetchone()
    return row["active_investigation_id"] if row else None


def _read_graph(conn, investigation_id=None):
    _ensure_table(conn)
    target = investigation_id or _active_investigation_id(conn)
    row = conn.execute(
        "SELECT graph_json, updated_at FROM investigation_graphs WHERE investigation_id = ?",
        (target,),
    ).fetchone()
    if not row:
        return {"nodes": [], "edges": [], "updated_at": None, "investigation_id": target}
    try:
        graph = json.loads(row["graph_json"])
    except (TypeError, ValueError):
        graph = {"nodes": [], "edges": []}
    return {
        "nodes": graph.get("nodes", []) if isinstance(graph, dict) else [],
        "edges": graph.get("edges", []) if isinstance(graph, dict) else [],
        "updated_at": row["updated_at"],
        "investigation_id": target,
    }


def list_investigations():
    with get_db() as conn:
        _ensure_table(conn)
        active_id = _active_investigation_id(conn)
        rows = conn.execute("""
            SELECT i.id, i.name, i.created_at, i.updated_at,
                   COALESCE(json_array_length(g.graph_json, '$.nodes'), 0) AS node_count,
                   COALESCE(json_array_length(g.graph_json, '$.edges'), 0) AS edge_count
            FROM investigations i
            LEFT JOIN investigation_graphs g ON g.investigation_id = i.id
            ORDER BY i.updated_at DESC, i.created_at DESC
        """).fetchall()
        return {
            "active_id": active_id,
            "items": [{
                "id": row["id"], "name": row["name"],
                "created_at": row["created_at"], "updated_at": row["updated_at"],
                "node_count": row["node_count"], "edge_count": row["edge_count"],
            } for row in rows],
        }


def get_cross_investigation_entities(limit=500):
    """Find normalized entities present in at least two saved investigations.

    This is a read-only comparison: it never merges or rewrites investigation graphs.
    """
    try:
        limit = max(1, min(1000, int(limit)))
    except (TypeError, ValueError):
        limit = 500

    with get_db() as conn:
        _ensure_table(conn)
        rows = conn.execute("""
            SELECT i.id AS investigation_id, i.name AS investigation_name,
                   g.graph_json
            FROM investigations i
            JOIN investigation_graphs g ON g.investigation_id = i.id
            ORDER BY i.name COLLATE NOCASE, i.id
        """).fetchall()

    matches = {}
    for row in rows:
        try:
            graph = json.loads(row["graph_json"] or "{}")
        except (TypeError, ValueError):
            continue
        if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list):
            continue
        seen_in_case = set()
        for node in graph["nodes"]:
            if not isinstance(node, dict):
                continue
            kind = str(node.get("type") or "").strip().lower()
            label = str(node.get("label") or "").strip()
            if kind not in _ALLOWED_TYPES or not label:
                continue
            identity = _node_identity(node)
            if identity in seen_in_case:
                continue
            seen_in_case.add(identity)
            # Domain names are case-insensitive and a trailing root dot is
            # presentation noise; expose one deterministic canonical label.
            display_label = label.rstrip(".").lower() if kind == "domain" else label
            item = matches.setdefault(identity, {
                "type": kind,
                "label": display_label[:180],
                "investigations": [],
            })
            item["investigations"].append({
                "id": row["investigation_id"],
                "name": row["investigation_name"],
            })

    shared = [item for item in matches.values() if len(item["investigations"]) >= 2]
    shared.sort(
        key=lambda item: (-len(item["investigations"]), item["type"], item["label"].casefold())
    )
    return {
        "items": shared[:limit],
        "count": len(shared),
        "investigations_compared": len(rows),
        "limit": limit,
    }


def create_investigation(name):
    import uuid
    clean_name = str(name or "").strip()
    if not clean_name or len(clean_name) > 100:
        raise ValueError("Название расследования должно содержать 1–100 символов.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    investigation_id = uuid.uuid4().hex
    with get_db() as conn:
        _ensure_table(conn)
        conn.execute(
            "INSERT INTO investigations (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (investigation_id, clean_name, now, now),
        )
        conn.execute(
            "INSERT INTO investigation_graphs (investigation_id, graph_json, updated_at) VALUES (?, ?, ?)",
            (investigation_id, json.dumps({"nodes": [], "edges": []}), now),
        )
        conn.execute(
            "UPDATE investigation_settings SET active_investigation_id = ? WHERE id = 1",
            (investigation_id,),
        )
        return {"id": investigation_id, "name": clean_name, "created_at": now, "updated_at": now,
                "node_count": 0, "edge_count": 0, "active_id": investigation_id}


def activate_investigation(investigation_id):
    with get_db() as conn:
        _ensure_table(conn)
        exists = conn.execute("SELECT id FROM investigations WHERE id = ?", (investigation_id,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        conn.execute("UPDATE investigation_settings SET active_investigation_id = ? WHERE id = 1", (investigation_id,))
        return _read_graph(conn, investigation_id)


def rename_investigation(investigation_id, name):
    clean_name = str(name or "").strip()
    if not clean_name or len(clean_name) > 100:
        raise ValueError("Название расследования должно содержать 1–100 символов.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db() as conn:
        _ensure_table(conn)
        result = conn.execute(
            "UPDATE investigations SET name = ?, updated_at = ? WHERE id = ?",
            (clean_name, now, investigation_id),
        )
        if not result.rowcount:
            raise ValueError("Расследование не найдено.")
        return {"id": investigation_id, "name": clean_name, "updated_at": now}


def delete_investigation(investigation_id):
    with get_db() as conn:
        _ensure_table(conn)
        ids = [row["id"] for row in conn.execute("SELECT id FROM investigations ORDER BY created_at, id").fetchall()]
        if investigation_id not in ids:
            raise ValueError("Расследование не найдено.")
        if len(ids) <= 1:
            raise ValueError("Нельзя удалить последнее расследование. Создайте другое перед удалением.")
        conn.execute("DELETE FROM investigation_graphs WHERE investigation_id = ?", (investigation_id,))
        # Evidence is stored in a separate table without a foreign-key constraint
        # for compatibility with older databases. Remove only evidence belonging
        # to this investigation when the Evidence Center table exists.
        evidence_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'investigation_evidence'"
        ).fetchone()
        if evidence_table:
            conn.execute(
                "DELETE FROM investigation_evidence WHERE investigation_id = ?",
                (investigation_id,),
            )
        findings_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'intelligence_findings'"
        ).fetchone()
        if findings_table:
            conn.execute(
                "DELETE FROM intelligence_findings WHERE investigation_id = ?",
                (investigation_id,),
            )
        conn.execute("DELETE FROM investigations WHERE id = ?", (investigation_id,))
        active_id = _active_investigation_id(conn)
        if active_id == investigation_id:
            next_id = next(item for item in ids if item != investigation_id)
            conn.execute("UPDATE investigation_settings SET active_investigation_id = ? WHERE id = 1", (next_id,))
        return {"deleted_id": investigation_id, "active_id": _active_investigation_id(conn)}


def _touch_investigation(conn, investigation_id, updated_at):
    conn.execute("UPDATE investigations SET updated_at = ? WHERE id = ?", (updated_at, investigation_id))

def _clean_provenance(raw):
    """Validate compact, non-executable evidence metadata for graph entities."""
    if not isinstance(raw, dict):
        return {}
    result = {}
    for key, limit in (("source", 120), ("tool_id", 80), ("observed_at", 80), ("evidence", 1000)):
        value = raw.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value.strip()[:limit]
    source_url = raw.get("source_url")
    if isinstance(source_url, str) and source_url.strip():
        candidate = source_url.strip()[:1000]
        parsed = urlparse(candidate)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            result["source_url"] = candidate
    platform = raw.get("platform")
    if isinstance(platform, str) and platform.strip():
        result["platform"] = platform.strip()[:40]
    try:
        person_id = int(raw.get("person_id"))
        if person_id > 0:
            result["person_id"] = person_id
    except (TypeError, ValueError):
        pass
    try:
        confidence = float(raw.get("confidence"))
        if 0 <= confidence <= 1:
            result["confidence"] = round(confidence, 3)
    except (TypeError, ValueError):
        pass
    history = raw.get("history")
    if isinstance(history, list):
        clean_history = []
        for item in history[-50:]:
            if not isinstance(item, dict):
                continue
            entry = {}
            for key, limit in (("observed_at", 80), ("source", 120), ("tool_id", 80), ("evidence", 1000)):
                value = item.get(key)
                if isinstance(value, str) and value.strip():
                    entry[key] = value.strip()[:limit]
            try:
                score = float(item.get("confidence"))
                if 0 <= score <= 1:
                    entry["confidence"] = round(score, 3)
            except (TypeError, ValueError):
                pass
            url = item.get("source_url")
            if isinstance(url, str) and url.strip():
                parsed = urlparse(url.strip())
                if parsed.scheme in {"http", "https"} and parsed.netloc:
                    entry["source_url"] = url.strip()[:1000]
            if entry:
                clean_history.append(entry)
        if clean_history:
            result["history"] = clean_history
    return result


def validate_graph_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("Ожидается JSON-объект с nodes и edges.")
    raw_nodes = payload.get("nodes")
    raw_edges = payload.get("edges")
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        raise ValueError("Поля nodes и edges должны быть массивами.")
    if len(raw_nodes) > _MAX_NODES or len(raw_edges) > _MAX_EDGES:
        raise ValueError("Превышен лимит графа: 1000 узлов и 3000 связей.")

    nodes = []
    seen = set()
    for index, raw in enumerate(raw_nodes):
        if not isinstance(raw, dict):
            raise ValueError(f"Некорректный узел №{index + 1}.")
        node_id = str(raw.get("id") or "").strip()
        kind = str(raw.get("type") or "").strip().lower()
        label = str(raw.get("label") or "").strip()
        if not _ID_RE.fullmatch(node_id):
            raise ValueError(f"Некорректный id узла №{index + 1}.")
        if node_id in seen:
            raise ValueError(f"Повторяющийся id узла: {node_id}.")
        if kind not in _ALLOWED_TYPES:
            raise ValueError(f"Недопустимый тип узла: {kind}.")
        if not label or len(label) > 180:
            raise ValueError(f"Название узла №{index + 1} должно содержать 1–180 символов.")
        identity_key = str(raw.get("identity_key") or "").strip()
        if len(identity_key) > 240 or any(ord(char) < 32 for char in identity_key):
            raise ValueError(f"Некорректный identity_key узла №{index + 1}.")
        seen.add(node_id)
        try:
            x = float(raw.get("x", 0))
            y = float(raw.get("y", 0))
        except (TypeError, ValueError):
            x, y = 0, 0
        clean_node = {
            "id": node_id,
            "type": kind,
            "label": label,
            "details": str(raw.get("details") or "")[:1200],
            "provenance": _clean_provenance(raw.get("provenance")),
            "x": max(-100000, min(100000, x)) if x else None,
            "y": max(25, min(12000, y)) if y else None,
        }
        if identity_key:
            clean_node["identity_key"] = identity_key[:240]
        nodes.append(clean_node)

    edges = []
    edge_seen = set()
    for index, raw in enumerate(raw_edges):
        if not isinstance(raw, dict):
            raise ValueError(f"Некорректная связь №{index + 1}.")
        source = str(raw.get("source") or "").strip()
        target = str(raw.get("target") or "").strip()
        label = str(raw.get("label") or "Связь").strip()[:100]
        directed = raw.get("directed", True)
        if not isinstance(directed, bool):
            raise ValueError(f"Поле directed связи №{index + 1} должно быть логическим.")
        if not source or not target or source == target:
            raise ValueError(f"Некорректные концы связи №{index + 1}.")
        key = (source, target, label, directed)
        if key not in edge_seen:
            edge_seen.add(key)
            edges.append({
                "source": source, "target": target, "label": label or "Связь",
                "directed": directed, "provenance": _clean_provenance(raw.get("provenance")),
            })
    return {"nodes": nodes, "edges": edges}


def get_graph_data(investigation_id=None):
    with get_db() as conn:
        graph = _read_graph(conn, investigation_id)
    # Upgrade legacy generic host nodes on first page load, not only after a
    # later scan/merge. Only enter the write path when a platform URL exists.
    needs_promotion = any(
        isinstance(node, dict)
        and str(node.get("type") or "").lower() == "domain"
        and str(node.get("label") or "").strip().lower().rstrip(".") in {"ok.ru", "wa.me"}
        and bool(re.search(r"https?://", str(node.get("details") or "") + " " + str((node.get("provenance") or {}).get("source_url") or ""), re.IGNORECASE))
        for node in graph.get("nodes", [])
    )
    identities = [_node_identity(node) for node in graph.get("nodes", []) if isinstance(node, dict)]
    has_duplicate_nodes = len(identities) != len(set(identities))
    edge_keys = [
        (edge.get("source"), edge.get("target"), str(edge.get("label") or "").casefold(),
         edge.get("directed", True) is not False)
        for edge in graph.get("edges", []) if isinstance(edge, dict)
    ]
    has_duplicate_edges = len(edge_keys) != len(set(edge_keys))
    if needs_promotion or has_duplicate_nodes or has_duplicate_edges:
        # Repair legacy duplicate nodes/edges on read; merge_graph_data remaps
        # edge endpoints and preserves accumulated provenance before writing.
        return merge_graph_data({"nodes": [], "edges": []}, investigation_id)
    return graph


def _graph_snapshot_payload(graph):
    """Exclude visual coordinates so moving nodes does not create a new scan snapshot."""
    return {
        "nodes": [
            {key: value for key, value in node.items() if key not in {"x", "y"}}
            for node in graph.get("nodes", [])
        ],
        "edges": graph.get("edges", []),
    }


def _capture_graph_snapshot(conn, graph, investigation_id, captured_at):
    snapshot = _graph_snapshot_payload(graph)
    if not snapshot["nodes"] and not snapshot["edges"]:
        previous = conn.execute(
            "SELECT 1 FROM graph_snapshots WHERE investigation_id = ? LIMIT 1",
            (investigation_id,),
        ).fetchone()
        if not previous:
            return
    encoded = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    fingerprint = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    latest = conn.execute(
        "SELECT fingerprint FROM graph_snapshots WHERE investigation_id = ? ORDER BY id DESC LIMIT 1",
        (investigation_id,),
    ).fetchone()
    if latest and latest["fingerprint"] == fingerprint:
        return
    conn.execute(
        "INSERT INTO graph_snapshots (investigation_id, captured_at, graph_json, fingerprint) VALUES (?, ?, ?, ?)",
        (investigation_id, captured_at, json.dumps(graph, ensure_ascii=False), fingerprint),
    )
    conn.execute(
        """DELETE FROM graph_snapshots
           WHERE investigation_id = ? AND id NOT IN (
               SELECT id FROM graph_snapshots WHERE investigation_id = ? ORDER BY id DESC LIMIT 100
           )""",
        (investigation_id, investigation_id),
    )


def _write_graph(conn, graph, investigation_id=None):
    target = investigation_id or _active_investigation_id(conn)
    if not target:
        raise ValueError("Нет активного расследования.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    stored = {"nodes": graph["nodes"], "edges": graph["edges"]}
    conn.execute(
        """INSERT INTO investigation_graphs (investigation_id, graph_json, updated_at)
           VALUES (?, ?, ?)
           ON CONFLICT(investigation_id) DO UPDATE SET graph_json = excluded.graph_json,
                                                       updated_at = excluded.updated_at""",
        (target, json.dumps(stored, ensure_ascii=False), now),
    )
    _touch_investigation(conn, target, now)
    _capture_graph_snapshot(conn, stored, target, now)
    return {**stored, "updated_at": now, "investigation_id": target}


def _node_identity(node):
    """Return a stable, type-aware identity used to collapse duplicate entities."""
    kind = str(node.get("type") or "").strip().lower()
    identity_key = str(node.get("identity_key") or "").strip().casefold()
    label = str(node.get("label") or "").strip().casefold()
    if kind == "account" and identity_key:
        # Account identity is platform + canonical profile identifier/URL.
        # Ignore URL case, tracking parameters and trailing slashes so the same
        # social profile found by different modules collapses into one node.
        if identity_key.startswith("social:"):
            parts = identity_key.split(":", 2)
            if len(parts) == 3:
                platform, identifier = parts[1], parts[2]
                platform_aliases = {
                    "одноклассники": "ok", "ok.ru": "ok", "ok": "ok",
                    "вконтакте": "vk", "vkontakte": "vk", "vk.com": "vk", "vk": "vk",
                    "telegram": "telegram", "tg": "telegram",
                    "instagram": "instagram", "ig": "instagram",
                    "whatsapp": "whatsapp", "wa": "whatsapp",
                    "facebook": "facebook", "fb": "facebook",
                    "tiktok": "tiktok", "tt": "tiktok",
                    "twitter": "x", "x": "x",
                    "youtube": "youtube", "yt": "youtube",
                    "linkedin": "linkedin", "in": "linkedin",
                }
                platform = platform_aliases.get(platform.casefold(), platform.casefold())
                if identifier.startswith(("http://", "https://")):
                    parsed = urlparse(identifier)
                    host = (parsed.hostname or "").lower().removeprefix("www.")
                    path = (parsed.path or "/").rstrip("/").casefold() or "/"
                    identifier = host + path
                else:
                    identifier = identifier.strip().casefold()
                return kind, "social:" + platform.casefold() + ":" + identifier
        return kind, identity_key.casefold()
    if kind == "person":
        if identity_key.startswith("person-db:"):
            # A database profile is identified by its immutable row ID, not its display name.
            return kind, identity_key
        provenance = node.get("provenance") if isinstance(node.get("provenance"), dict) else {}
        person_id = provenance.get("person_id")
        if not person_id:
            match = re.search(r"(?:person:db:|people-db-)([0-9]+)$", str(node.get("id") or ""))
            person_id = match.group(1) if match else None
        if person_id:
            return kind, "person-db:" + str(person_id)
    if kind == "location" and identity_key.startswith("location:"):
        return kind, identity_key
    if kind == "phone" and identity_key.startswith("phone:"):
        # A phone entity is identified by normalized digits, independent of formatting/source.
        return kind, re.sub(r"\D", "", identity_key.split(":", 1)[1])
    if kind == "domain":
        # A www host is a distinct DNS name; do not collapse it into its parent.
        label = label.rstrip(".")
    elif kind == "email":
        label = label.strip()
    elif kind == "phone":
        # Formatting differences must not create duplicate phone entities.
        label = re.sub(r"\D", "", label)
    return kind, label


def _merge_node_details(existing, incoming):
    """Preserve distinct provenance/details without repeating identical text."""
    parts = []
    for value in (existing, incoming):
        for line in str(value or "").replace(chr(92) + "n", chr(10)).splitlines():
            clean = line.strip()
            if clean and clean not in parts:
                parts.append(clean)
    return chr(10).join(parts)[:1200]

def _provenance_snapshot(value):
    """Create a compact, timestamped record of one evidence observation."""
    if not isinstance(value, dict):
        return None
    keys = ("source", "tool_id", "evidence", "source_url", "confidence", "platform", "person_id")
    if not any(value.get(key) not in (None, "") for key in keys):
        return None
    snapshot = {key: value[key] for key in keys if key in value}
    snapshot["observed_at"] = value.get("observed_at") or datetime.now(timezone.utc).isoformat(timespec="seconds")
    return snapshot


def _merge_provenance(existing, incoming):
    """Merge provenance and append a history entry when new evidence is observed."""
    old = existing if isinstance(existing, dict) else {}
    new = incoming if isinstance(incoming, dict) else {}
    merged = dict(old)
    for key in ("source", "tool_id", "evidence"):
        values = []
        for raw in (old.get(key), new.get(key)):
            if not isinstance(raw, str):
                continue
            for value in raw.split(" | "):
                clean = value.strip()
                if clean and clean not in values:
                    values.append(clean)
        if values:
            merged[key] = " | ".join(values)[:1000]
    for key in ("source_url", "observed_at", "confidence", "platform", "person_id"):
        if key in new:
            merged[key] = new[key]

    history = list(old.get("history") or [])[-50:]
    signature = lambda item: tuple((key, item.get(key)) for key in ("observed_at", "source", "tool_id", "evidence", "source_url", "confidence"))
    if not history:
        previous = _provenance_snapshot(old)
        if previous:
            history.append(previous)
    for entry in (new.get("history", []) if isinstance(new.get("history"), list) else []):
        if isinstance(entry, dict) and (not history or signature(history[-1]) != signature(entry)):
            history.append(entry)
    latest = _provenance_snapshot(new)
    if latest and (not history or signature(history[-1]) != signature(latest)):
        history.append(latest)
    if history:
        merged["history"] = history[-50:]
    return merged


def _ensure_edge_history(provenance):
    """Seed history for a newly stored edge without changing its current metadata."""
    value = dict(provenance or {})
    if not value.get("history"):
        snapshot = _provenance_snapshot(value)
        if snapshot:
            value["history"] = [snapshot]
    return value


def _promote_profile_url_nodes(raw_nodes, raw_edges):
    """Split legacy platform-host nodes into one account node per exact profile URL."""
    nodes = [dict(node) for node in raw_nodes]
    edges = [dict(edge) for edge in raw_edges]
    additions = []
    added_edges = []
    for node in nodes:
        if str(node.get("type") or "").lower() != "domain":
            continue
        host = str(node.get("label") or "").strip().lower().rstrip(".")
        if host not in {"ok.ru", "wa.me"}:
            continue
        details = str(node.get("details") or "").replace(chr(92) + "n", chr(10))
        provenance = node.get("provenance") if isinstance(node.get("provenance"), dict) else {}
        source_url = str(provenance.get("source_url") or "")
        candidates = re.findall(r"https?://[^\s]+", details + " " + source_url, flags=re.IGNORECASE)
        recognized = []
        for candidate in candidates:
            candidate = candidate.rstrip("),.;]")
            parsed = urlparse(candidate)
            parsed_host = (parsed.hostname or "").lower().removeprefix("www.")
            if host == "ok.ru" and parsed_host == "ok.ru":
                match = re.match(r"^/profile/(\d+)(?:/|$)", parsed.path, flags=re.IGNORECASE)
                if match:
                    identifier = match.group(1)
                    profile_url = parsed.scheme + "://" + parsed.netloc + parsed.path
                    recognized.append(("ok", identifier, profile_url))
            elif host == "wa.me" and parsed_host == "wa.me":
                match = re.match(r"^/(\+?\d{7,15})/?$", parsed.path)
                if match:
                    identifier = re.sub(r"\D", "", match.group(1))
                    recognized.append(("wa", identifier, "https://wa.me/" + identifier))
        unique = list(dict.fromkeys(recognized))
        if not unique:
            continue

        original_id = str(node.get("id") or "")
        original_edges = [
            dict(edge) for edge in edges
            if edge.get("source") == original_id or edge.get("target") == original_id
        ]
        # Keep explanatory text, but remove lines containing any of the
        # profile URLs so each newly split account receives only its own URL.
        url_values = [item[2] for item in unique]
        common_lines = [
            line.strip() for line in details.splitlines()
            if line.strip() and not any(url in line for url in url_values)
        ]
        common_details = chr(10).join(common_lines)

        for index, (platform, identifier, profile_url) in enumerate(unique):
            identity_key = ("ok.ru:profile:" if platform == "ok" else "wa.me:") + identifier
            if platform == "ok":
                account_label = "Одноклассники · ID " + identifier
                platform_name = "Одноклассники"
                phone_label = None
            else:
                phone_label = "+" + identifier
                account_label = "WhatsApp · " + phone_label
                platform_name = "WhatsApp"

            if index == 0:
                account = node
            else:
                account_id = "account-" + hashlib.sha256(identity_key.encode("utf-8")).hexdigest()[:20]
                account = {
                    "id": account_id,
                    "type": "account",
                    "label": account_label,
                    "details": "",
                    "provenance": dict(provenance),
                    "x": (node.get("x") or 0) + index * 210,
                    "y": node.get("y") or 0,
                }
                additions.append(account)
                # The legacy host node may have represented several account
                # URLs; preserve its old relationships for each split account.
                for old_edge in original_edges:
                    cloned = dict(old_edge)
                    if cloned.get("source") == original_id:
                        cloned["source"] = account_id
                    if cloned.get("target") == original_id:
                        cloned["target"] = account_id
                    added_edges.append(cloned)

            account["type"] = "account"
            account["label"] = account_label
            account["identity_key"] = identity_key
            account_details = chr(10).join([
                "Платформа: " + platform_name,
                "Идентификатор: " + (identifier if platform == "ok" else phone_label),
                "URL профиля: " + profile_url,
            ])
            account["details"] = _merge_node_details(common_details, account_details)

            if phone_label:
                phone_id = "phone-wa-" + hashlib.sha256(identifier.encode("ascii")).hexdigest()[:20]
                additions.append({
                    "id": phone_id,
                    "type": "phone",
                    "label": phone_label,
                    "details": "Номер телефона извлечён из персональной ссылки WhatsApp: " + profile_url,
                    "provenance": {
                        "source": "Graph normalization",
                        "evidence": "Номер указан в персональном URL wa.me.",
                    },
                    "x": (account.get("x") or 0) + 210,
                    "y": account.get("y") or 0,
                })
                added_edges.append({
                    "source": account["id"],
                    "target": phone_id,
                    "label": "ссылка WhatsApp указывает на номер",
                    "directed": True,
                    "provenance": {
                        "source": "Graph normalization",
                        "evidence": "Номер извлечён из URL wa.me.",
                    },
                })
    nodes.extend(additions)
    edges.extend(added_edges)
    return nodes, edges

def merge_graph_data(payload, investigation_id=None):
    incoming = validate_graph_payload(payload)
    with get_db() as conn:
        current = _read_graph(conn, investigation_id)
        current_nodes, current_edges = _promote_profile_url_nodes(current["nodes"], current["edges"])
        incoming_nodes, incoming_edges = _promote_profile_url_nodes(incoming["nodes"], incoming["edges"])

        # First collapse duplicates already stored in the investigation. This
        # also repairs graphs created by older versions of the panel.
        nodes_by_id = {}
        id_map = {}
        identity_to_id = {}
        for raw in current_nodes:
            node = dict(raw)
            identity = _node_identity(node)
            canonical_id = identity_to_id.get(identity)
            if canonical_id:
                canonical = nodes_by_id[canonical_id]
                canonical["details"] = _merge_node_details(canonical.get("details"), node.get("details"))
                if node.get("provenance"):
                    canonical["provenance"] = _merge_provenance(canonical.get("provenance"), node["provenance"])
                id_map[node["id"]] = canonical_id
            else:
                identity_to_id[identity] = node["id"]
                nodes_by_id[node["id"]] = node
                id_map[node["id"]] = node["id"]

        # Merge incoming nodes by semantic identity, not only by generated ID.
        for node in incoming_nodes:
            identity = _node_identity(node)
            canonical_id = identity_to_id.get(identity)
            if canonical_id:
                old = nodes_by_id[canonical_id]
                old["details"] = _merge_node_details(old.get("details"), node.get("details"))
                if node.get("provenance"):
                    old["provenance"] = _merge_provenance(old.get("provenance"), node["provenance"])
                if node["label"] and len(node["label"]) > len(old.get("label", "")):
                    old["label"] = node["label"]
                if node["x"] is not None:
                    old["x"] = node["x"]
                if node["y"] is not None:
                    old["y"] = node["y"]
                id_map[node["id"]] = canonical_id
            else:
                position = len(nodes_by_id)
                node["x"] = node["x"] or 50 + (position % 8) * 94
                node["y"] = node["y"] or 55 + (position // 8) * 95
                nodes_by_id[node["id"]] = node
                identity_to_id[identity] = node["id"]
                id_map[node["id"]] = node["id"]

        # Remap old and incoming edges to canonical nodes and deduplicate them.
        edges = []
        edge_index = {}
        for edge in list(current_edges) + incoming_edges:
            source = id_map.get(edge["source"], edge["source"])
            target = id_map.get(edge["target"], edge["target"])
            if source == target:
                continue
            if source not in nodes_by_id or target not in nodes_by_id:
                raise ValueError("Связь ссылается на узел, которого нет в графе.")
            label = str(edge.get("label") or "Связь").strip() or "Связь"
            directed = edge.get("directed", True) is not False
            key = (source, target, label.casefold(), directed)
            if key not in edge_index:
                edge_index[key] = len(edges)
                edges.append({
                    "source": source, "target": target, "label": label,
                    "directed": directed,
                    "provenance": _ensure_edge_history(edge.get("provenance")),
                })
            elif edge.get("provenance"):
                existing_edge = edges[edge_index[key]]
                existing_edge["provenance"] = _merge_provenance(existing_edge.get("provenance"), edge["provenance"])

        nodes = list(nodes_by_id.values())
        if len(nodes) > _MAX_NODES or len(edges) > _MAX_EDGES:
            raise ValueError("После объединения превышен лимит графа.")
        return _write_graph(conn, {"nodes": nodes, "edges": edges}, current["investigation_id"])


def replace_graph_data(payload, investigation_id=None):
    graph = validate_graph_payload(payload)
    ids = {node["id"] for node in graph["nodes"]}
    if any(edge["source"] not in ids or edge["target"] not in ids for edge in graph["edges"]):
        raise ValueError("Связь ссылается на неизвестный узел.")
    with get_db() as conn:
        current = _read_graph(conn, investigation_id)
        nodes = []
        for index, node in enumerate(graph["nodes"]):
            node["x"] = node["x"] or 50 + (index % 8) * 94
            node["y"] = node["y"] or 55 + (index // 8) * 95
            nodes.append(node)
        return _write_graph(conn, {"nodes": nodes, "edges": graph["edges"]}, current["investigation_id"])


def clear_graph_data(investigation_id=None):
    with get_db() as conn:
        current = _read_graph(conn, investigation_id)
        return _write_graph(conn, {"nodes": [], "edges": []}, current["investigation_id"])

def _graph_item_key(item, edge=False):
    if edge:
        return (str(item.get("source") or ""), str(item.get("target") or ""), str(item.get("label") or "").casefold())
    return str(item.get("id") or "")


def _graph_item_signature(item):
    return json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def get_graph_changes(investigation_id=None):
    """Compare the two latest distinct graph snapshots for an investigation."""
    with get_db() as conn:
        _ensure_table(conn)
        target = investigation_id or _active_investigation_id(conn)
        if not target:
            return {"available": False, "reason": "Нет активного расследования.", "snapshots": []}
        rows = conn.execute(
            """SELECT id, captured_at, graph_json FROM graph_snapshots
               WHERE investigation_id = ? ORDER BY id DESC LIMIT 2""",
            (target,),
        ).fetchall()
        snapshots = [
            {"id": row["id"], "captured_at": row["captured_at"], "graph": json.loads(row["graph_json"])}
            for row in reversed(rows)
        ]
        if len(snapshots) < 2:
            return {
                "available": False,
                "reason": "Для сравнения нужны минимум два разных состояния графа.",
                "snapshots": [{"id": item["id"], "captured_at": item["captured_at"]} for item in snapshots],
            }

        before, after = snapshots
        old_nodes = {_graph_item_key(item): item for item in before["graph"].get("nodes", [])}
        new_nodes = {_graph_item_key(item): item for item in after["graph"].get("nodes", [])}
        old_edges = {_graph_item_key(item, True): item for item in before["graph"].get("edges", [])}
        new_edges = {_graph_item_key(item, True): item for item in after["graph"].get("edges", [])}

        def classify(old_map, new_map):
            added = [new_map[key] for key in sorted(new_map.keys() - old_map.keys(), key=str)]
            removed = [old_map[key] for key in sorted(old_map.keys() - new_map.keys(), key=str)]
            changed = []
            for key in sorted(old_map.keys() & new_map.keys(), key=str):
                old_item, new_item = old_map[key], new_map[key]
                if _graph_item_signature(old_item) != _graph_item_signature(new_item):
                    changed.append({"before": old_item, "after": new_item})
            return added, removed, changed

        added_nodes, removed_nodes, changed_nodes = classify(old_nodes, new_nodes)
        added_edges, removed_edges, changed_edges = classify(old_edges, new_edges)
        # Include only executions explicitly associated with this investigation
        # and performed between the two compared graph snapshots.
        operations = []
        runs_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'runs'"
        ).fetchone()
        if runs_table:
            run_columns = {row["name"] for row in conn.execute("PRAGMA table_info(runs)").fetchall()}
            if "investigation_id" in run_columns:
                run_rows = conn.execute(
                    """SELECT id, tool_id, created_at, error_text, result_json
                       FROM runs
                       WHERE investigation_id = ?
                         AND datetime(created_at) >= datetime(?)
                         AND datetime(created_at) <= datetime(?)
                       ORDER BY datetime(created_at), id""",
                    (target, before["captured_at"], after["captured_at"]),
                ).fetchall()
                for run in run_rows:
                    try:
                        run_result = json.loads(run["result_json"]) if run["result_json"] else {}
                    except (TypeError, ValueError):
                        run_result = {}
                    run_result = run_result if isinstance(run_result, dict) else {}
                    run_stats = run_result.get("stats") if isinstance(run_result.get("stats"), dict) else {}
                    status = "error" if run["error_text"] or run_result.get("success") is False else (
                        "success" if run_result.get("success") is True else "unknown"
                    )
                    operations.append({
                        "id": run["id"],
                        "tool_id": run["tool_id"],
                        "created_at": run["created_at"],
                        "status": status,
                        "duration_ms": run_stats.get("duration_ms"),
                        "unique_urls": run_stats.get("unique_urls"),
                        "unique_hosts": run_stats.get("unique_hosts"),
                    })

        return {
            "available": True,
            "investigation_id": target,
            "from": {"id": before["id"], "captured_at": before["captured_at"]},
            "to": {"id": after["id"], "captured_at": after["captured_at"]},
            "operations": operations,
            "summary": {
                "added_nodes": len(added_nodes), "removed_nodes": len(removed_nodes),
                "changed_nodes": len(changed_nodes), "added_edges": len(added_edges),
                "removed_edges": len(removed_edges), "changed_edges": len(changed_edges),
            },
            "nodes": {"added": added_nodes, "removed": removed_nodes, "changed": changed_nodes},
            "edges": {"added": added_edges, "removed": removed_edges, "changed": changed_edges},
        }



def get_graph_timeline(investigation_id=None, limit=200):
    """Build a bounded chronology from graph snapshots and recorded evidence history.

    Removal from a saved graph is deliberately reported as a graph edit, never
    as proof that a source stopped confirming an entity or relationship.
    """
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        limit = 200
    with get_db() as conn:
        _ensure_table(conn)
        target = investigation_id or _active_investigation_id(conn)
        if not target:
            return {"available": False, "reason": "Нет активного расследования.", "items": []}
        exists = conn.execute("SELECT 1 FROM investigations WHERE id = ?", (target,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        rows = conn.execute(
            """SELECT id, captured_at, graph_json FROM graph_snapshots
               WHERE investigation_id = ? ORDER BY id ASC LIMIT 100""",
            (target,),
        ).fetchall()

    events = []
    previous_nodes = {}
    previous_edges = {}
    evidence_seen = set()

    def add_event(kind, occurred_at, entity_type, label, details, source="", tool_id="", source_url="", confidence=None, snapshot_id=None):
        events.append({
            "kind": kind, "occurred_at": occurred_at, "entity_type": entity_type,
            "label": label, "details": details, "source": source, "tool_id": tool_id,
            "source_url": source_url, "confidence": confidence, "snapshot_id": snapshot_id,
        })

    for row in rows:
        try:
            graph = json.loads(row["graph_json"] or "{}")
        except (TypeError, ValueError):
            graph = {}
        graph = graph if isinstance(graph, dict) else {}
        nodes = {str(item.get("id")): item for item in graph.get("nodes", []) if isinstance(item, dict) and item.get("id")}
        edges = {_graph_item_key(item, True): item for item in graph.get("edges", []) if isinstance(item, dict)}
        captured_at = row["captured_at"]

        for node_id, node in nodes.items():
            label = str(node.get("label") or node_id)
            if node_id not in previous_nodes:
                add_event("node_added", captured_at, node.get("type", "entity"), label, "Объект появился в сохранённом графе.", snapshot_id=row["id"])
            provenance = node.get("provenance") if isinstance(node.get("provenance"), dict) else {}
            provenance_history = provenance.get("history") if isinstance(provenance.get("history"), list) else []
            if not provenance_history and any(provenance.get(key) not in (None, "") for key in ("source", "tool_id", "evidence", "source_url", "confidence")):
                provenance_history = [provenance]
            for entry in provenance_history:
                if not isinstance(entry, dict):
                    continue
                signature = (("node", node_id), _graph_item_signature(entry))
                if signature in evidence_seen:
                    continue
                evidence_seen.add(signature)
                add_event("evidence", entry.get("observed_at") or captured_at, node.get("type", "entity"), label,
                          entry.get("evidence") or "Зафиксировано наблюдение источника.",
                          entry.get("source", ""), entry.get("tool_id", ""), entry.get("source_url", ""),
                          entry.get("confidence"), row["id"])

        for edge_key, edge in edges.items():
            source_node = nodes.get(edge.get("source"), previous_nodes.get(edge.get("source"), {}))
            target_node = nodes.get(edge.get("target"), previous_nodes.get(edge.get("target"), {}))
            label = str(edge.get("label") or "Связь")
            description = str(source_node.get("label") or edge.get("source")) + " → " + str(target_node.get("label") or edge.get("target")) + " · " + label
            if edge_key not in previous_edges:
                add_event("edge_added", captured_at, "relationship", description, "Связь появилась в сохранённом графе.", snapshot_id=row["id"])
            provenance = edge.get("provenance") if isinstance(edge.get("provenance"), dict) else {}
            provenance_history = provenance.get("history") if isinstance(provenance.get("history"), list) else []
            if not provenance_history and any(provenance.get(key) not in (None, "") for key in ("source", "tool_id", "evidence", "source_url", "confidence")):
                provenance_history = [provenance]
            for entry in provenance_history:
                if not isinstance(entry, dict):
                    continue
                signature = (("edge", edge_key), _graph_item_signature(entry))
                if signature in evidence_seen:
                    continue
                evidence_seen.add(signature)
                add_event("evidence", entry.get("observed_at") or captured_at, "relationship", description,
                          entry.get("evidence") or "Зафиксировано наблюдение связи.",
                          entry.get("source", ""), entry.get("tool_id", ""), entry.get("source_url", ""),
                          entry.get("confidence"), row["id"])

        for node_id, node in previous_nodes.items():
            if node_id not in nodes:
                add_event("node_removed", captured_at, node.get("type", "entity"), str(node.get("label") or node_id),
                          "Объект удалён из сохранённого графа; это не означает, что источники перестали его подтверждать.",
                          snapshot_id=row["id"])
        for edge_key, edge in previous_edges.items():
            if edge_key not in edges:
                add_event("edge_removed", captured_at, "relationship",
                          str(edge.get("source")) + " → " + str(edge.get("target")) + " · " + str(edge.get("label") or "Связь"),
                          "Связь удалена из сохранённого графа; это не означает опровержение связи источниками.",
                          snapshot_id=row["id"])
        previous_nodes, previous_edges = nodes, edges

    events.sort(key=lambda item: (str(item.get("occurred_at") or ""), item.get("kind", ""), item.get("label", "")), reverse=True)
    return {
        "available": bool(rows), "investigation_id": target, "snapshot_count": len(rows),
        "count": min(len(events), limit), "items": events[:limit],
        "notice": "События удаления отражают изменения сохранённого графа, а не прекращение подтверждения со стороны источников.",
    }



def get_graph_replay(investigation_id=None, snapshot_id=None):
    """List saved graph states or return one exact state for read-only replay."""
    with get_db() as conn:
        _ensure_table(conn)
        target = investigation_id or _active_investigation_id(conn)
        if not target:
            return {"available": False, "reason": "Нет активного расследования.", "snapshots": []}
        exists = conn.execute("SELECT 1 FROM investigations WHERE id = ?", (target,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        if snapshot_id is not None:
            try:
                requested_id = int(snapshot_id)
            except (TypeError, ValueError):
                raise ValueError("Некорректный идентификатор снимка.")
            row = conn.execute(
                """SELECT id, captured_at, graph_json FROM graph_snapshots
                   WHERE investigation_id = ? AND id = ?""",
                (target, requested_id),
            ).fetchone()
            if not row:
                raise ValueError("Снимок не найден в выбранном расследовании.")
            try:
                graph = json.loads(row["graph_json"] or "{}")
            except (TypeError, ValueError):
                raise ValueError("Сохранённый снимок повреждён.")
            if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("edges"), list):
                raise ValueError("Формат сохранённого снимка некорректен.")
            return {
                "available": True, "investigation_id": target,
                "snapshot": {"id": row["id"], "captured_at": row["captured_at"], "graph": graph},
            }
        rows = conn.execute(
            """SELECT id, captured_at, graph_json FROM graph_snapshots
               WHERE investigation_id = ? ORDER BY id ASC LIMIT 100""",
            (target,),
        ).fetchall()
        snapshots = []
        for row in rows:
            try:
                graph = json.loads(row["graph_json"] or "{}")
            except (TypeError, ValueError):
                graph = {}
            graph = graph if isinstance(graph, dict) else {}
            snapshots.append({
                "id": row["id"], "captured_at": row["captured_at"],
                "node_count": len(graph.get("nodes", [])) if isinstance(graph.get("nodes"), list) else 0,
                "edge_count": len(graph.get("edges", [])) if isinstance(graph.get("edges"), list) else 0,
            })
        return {
            "available": bool(snapshots), "investigation_id": target,
            "count": len(snapshots), "snapshots": snapshots,
            "notice": "Просмотр снимка не изменяет текущее состояние расследования.",
        }


def list_investigation_notes(investigation_id=None):
    """Return notes for the selected or active investigation."""
    with get_db() as conn:
        target = investigation_id or _active_investigation_id(conn)
        if not target:
            return {"items": [], "investigation_id": None}
        exists = conn.execute("SELECT 1 FROM investigations WHERE id = ?", (target,)).fetchone()
        if not exists:
            raise ValueError("Расследование не найдено.")
        rows = conn.execute(
            """SELECT id, content, created_at, updated_at
               FROM investigation_notes WHERE investigation_id = ?
               ORDER BY updated_at DESC, created_at DESC""",
            (target,),
        ).fetchall()
        return {"investigation_id": target, "items": [dict(row) for row in rows]}


def create_investigation_note(content, investigation_id=None):
    """Create a plain-text note attached to an investigation."""
    import uuid
    clean = str(content or "").strip()
    if not clean:
        raise ValueError("Заметка не может быть пустой.")
    if len(clean) > 5000:
        raise ValueError("Заметка не должна превышать 5000 символов.")
    with get_db() as conn:
        target = investigation_id or _active_investigation_id(conn)
        if not target or not conn.execute("SELECT 1 FROM investigations WHERE id = ?", (target,)).fetchone():
            raise ValueError("Расследование не найдено.")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        note_id = uuid.uuid4().hex
        conn.execute(
            """INSERT INTO investigation_notes (id, investigation_id, content, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (note_id, target, clean, now, now),
        )
        _touch_investigation(conn, target, now)
        return {"id": note_id, "investigation_id": target, "content": clean, "created_at": now, "updated_at": now}


def delete_investigation_note(note_id, investigation_id=None):
    with get_db() as conn:
        target = investigation_id or _active_investigation_id(conn)
        cursor = conn.execute(
            "DELETE FROM investigation_notes WHERE id = ? AND investigation_id = ?",
            (str(note_id or ""), target),
        )
        if cursor.rowcount != 1:
            raise ValueError("Заметка не найдена в текущем расследовании.")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _touch_investigation(conn, target, now)
        return {"deleted_id": note_id, "investigation_id": target}
