"""Convert SpiderFoot events into evidence-attributed relationship graph data.

Only well-known entity event types are imported. Unknown event types are ignored.
A source-to-entity edge is created only when SpiderFoot supplies a source value
that matches another imported entity or the scan target. Otherwise the entity
is retained without an invented relationship.
"""
from __future__ import annotations

import hashlib
import ipaddress
import re
from urllib.parse import urlparse


_EVENT_TYPES = {
    "DOMAIN_NAME": ("domain", "Домен"),
    "INTERNET_NAME": ("domain", "Имя хоста"),
    "AFFILIATE_INTERNET_NAME": ("domain", "Связанный домен"),
    "INTERNET_NAME_UNRESOLVED": ("domain", "Не разрешённое имя"),
    "DNS_NAME": ("domain", "DNS-имя"),
    "HOSTNAME": ("domain", "Имя хоста"),
    "IP_ADDRESS": ("ip", "IP-адрес"),
    "IPV6_ADDRESS": ("ip", "IPv6-адрес"),
    "EMAILADDR": ("email", "Email"),
    "EMAIL_ADDRESS": ("email", "Email"),
    "PHONE_NUMBER": ("phone", "Телефон"),
    "HUMAN_NAME": ("person", "Имя человека"),
    "PERSON_NAME": ("person", "Имя человека"),
    "COMPANY_NAME": ("organization", "Организация"),
    "ORG_NAME": ("organization", "Организация"),
    "DNS_A": ("ip", "DNS A"),
    "DNS_AAAA": ("ip", "DNS AAAA"),
}
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_PHONE_RE = re.compile(r"^\+?[0-9][0-9().\s-]{5,24}$")


def _text(value, limit=500):
    if isinstance(value, str):
        return value.strip()[:limit]
    if isinstance(value, (int, float)):
        return str(value)
    return ""


def _classify_target(value):
    raw = _text(value, 300)
    if not raw:
        return None
    candidate = raw
    if "://" in raw:
        try:
            candidate = urlparse(raw).hostname or ""
        except ValueError:
            candidate = ""
    candidate = candidate.strip().strip("[]").rstrip(".")
    try:
        ipaddress.ip_address(candidate)
        return "ip", candidate
    except ValueError:
        pass
    if _EMAIL_RE.fullmatch(candidate):
        return "email", candidate.lower()
    if _PHONE_RE.fullmatch(candidate) and sum(char.isdigit() for char in candidate) >= 7:
        return "phone", re.sub(r"[^+0-9]", "", candidate)
    if "." in candidate and not any(char.isspace() for char in candidate):
        return "domain", candidate.lower()
    return None


def _classify_event(event):
    if not isinstance(event, dict):
        return None
    event_type = _text(event.get("type"), 100).upper()
    mapping = _EVENT_TYPES.get(event_type)
    if not mapping:
        return None
    value = _text(event.get("data"), 500)
    if not value or len(value) > 180 or "\n" in value or "\r" in value:
        return None
    kind, relation = mapping
    if kind == "domain":
        candidate = value
        if "://" in candidate:
            candidate = urlparse(candidate).hostname or ""
        candidate = candidate.strip().rstrip(".")
        if not candidate or any(char.isspace() for char in candidate):
            return None
        value = candidate
    elif kind == "email":
        if not _EMAIL_RE.fullmatch(value):
            return None
        value = value.lower()
    elif kind == "ip":
        try:
            value = str(ipaddress.ip_address(value.strip("[]")))
        except ValueError:
            return None
    elif kind == "phone":
        if not _PHONE_RE.fullmatch(value) or sum(char.isdigit() for char in value) < 7:
            return None
        value = re.sub(r"[^+0-9]", "", value)
    return kind, value, relation, event_type


def _node_id(kind, value):
    digest = hashlib.sha256((kind + ":" + value.casefold()).encode("utf-8")).hexdigest()[:24]
    return "sf:" + kind + ":" + digest


def build_spiderfoot_graph_payload(target, events, scan_id="", observed_at=""):
    """Build a bounded graph payload without asserting unsupported direct links."""
    if not isinstance(events, list):
        events = []
    observed = _text(observed_at, 80)
    scan_ref = _text(scan_id, 80) or "unknown"
    root_class = _classify_target(target)
    nodes_by_id = {}
    value_to_id = {}

    if root_class:
        root_kind, root_value = root_class
        root_id = _node_id(root_kind, root_value)
        nodes_by_id[root_id] = {
            "id": root_id, "type": root_kind, "label": root_value,
            "details": "Цель сканирования SpiderFoot.",
            "provenance": {
                "source": "SpiderFoot", "tool_id": "spiderfoot",
                "observed_at": observed, "confidence": 0.25,
                "evidence": "Цель сканирования " + scan_ref + "; сама по себе не подтверждает связь с найденными объектами.",
            },
        }
        value_to_id[(root_kind, root_value.casefold())] = root_id

    event_records = []
    value_to_id_by_value = {}
    if root_class:
        value_to_id_by_value[root_class[1].casefold()] = root_id

    for event in events[:10000]:
        parsed = _classify_event(event)
        if not parsed:
            continue
        kind, value, relation, event_type = parsed
        node_id = _node_id(kind, value)
        module = _text(event.get("module"), 120) or "SpiderFoot"
        source = _text(event.get("source"), 180)
        source_data = _text(event.get("source_data"), 500)
        evidence_parts = ["Тип события: " + event_type, "Модуль: " + module, "Сканирование: " + scan_ref]
        if source:
            evidence_parts.append("Источник события: " + source)
        if source_data:
            evidence_parts.append("Данные источника: " + source_data)
        provenance = {
            "source": module, "tool_id": "spiderfoot",
            "observed_at": observed, "confidence": 0.55 if source else 0.3,
            "evidence": "; ".join(evidence_parts)[:1000],
        }
        if node_id in nodes_by_id:
            previous = nodes_by_id[node_id]["provenance"]
            previous["source"] = " | ".join(dict.fromkeys([previous["source"], module]))
            previous["evidence"] = (previous["evidence"] + " | " + provenance["evidence"])[:1000]
        else:
            nodes_by_id[node_id] = {
                "id": node_id, "type": kind, "label": value,
                "details": "SpiderFoot: " + event_type + ("\nМодуль: " + module) + ("\nСканирование: " + scan_ref),
                "provenance": provenance,
            }
        value_to_id[(kind, value.casefold())] = node_id
        value_to_id_by_value.setdefault(value.casefold(), node_id)
        event_records.append({
            "node_id": node_id, "relation": relation, "event_type": event_type,
            "module": module, "source": source, "source_data": source_data,
        })

    pending_edges = []
    for record in event_records:
        source = record["source"]
        parent_id = value_to_id_by_value.get(source.casefold()) if source else None
        has_source_parent = bool(parent_id and parent_id != record["node_id"])
        if not has_source_parent and root_class:
            parent_id = value_to_id.get((root_class[0], root_class[1].casefold()))
        if parent_id and parent_id != record["node_id"]:
            pending_edges.append({
                "source": parent_id, "target": record["node_id"],
                "label": record["relation"] if has_source_parent else "Обнаружено при сканировании",
                "provenance": {
                    "source": record["module"], "tool_id": "spiderfoot",
                    "observed_at": observed,
                    "confidence": 0.55 if has_source_parent else 0.3,
                    "evidence": ("SpiderFoot указал исходный объект: " + source + ". " if has_source_parent else
                                 "Объект найден в рамках сканирования; прямая связь с целью не утверждается. ")
                                + ("Тип события: " + record["event_type"] + "; " + record["source_data"])[:850],
                },
            })

    unique_edges = {}
    for edge in pending_edges:
        key = (edge["source"], edge["target"], edge["label"].casefold())
        if key not in unique_edges:
            unique_edges[key] = edge
    return {"nodes": list(nodes_by_id.values())[:1000], "edges": list(unique_edges.values())[:3000]}
