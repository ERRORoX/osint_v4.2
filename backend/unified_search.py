"""Unified, privacy-conscious search orchestration for OSINT Panel.

This layer routes a single user query to existing, allow-listed modules. It does
not scrape private profiles, authenticate to services, or infer identity from a
username/name match.
"""
from __future__ import annotations

import re
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
from urllib.parse import urlparse
from datetime import datetime, timezone

from tools import get_tool, run_tool
from db.data_center_search import search_data_center
from db.people_store import list_people
from db.graph_store import list_investigations

_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{2,64}$")
_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\\.)+[A-Za-z]{2,63}$")
_URL_RE = re.compile(r"https?://[^\s<>'\"\]]+", re.I)
_USERNAME_MODULES = ("sherlock", "maigret", "social-analyzer", "blackbird")


def classify_query(value: str) -> str:
    """Classify only unambiguous input forms; do not guess a person's identity."""
    query = " ".join(str(value or "").split())
    if _EMAIL_RE.fullmatch(query):
        return "email"
    if query.startswith("+") and len(re.sub(r"\D", "", query)) >= 7:
        return "phone"
    if len(re.sub(r"\D", "", query)) >= 7 and re.fullmatch(r"[0-9()\s.-]+", query):
        return "phone"
    if _DOMAIN_RE.fullmatch(query.rstrip(".")):
        return "domain"
    if _USERNAME_RE.fullmatch(query):
        return "username"
    return "name"


def _urls_from_output(output: str, source: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw in _URL_RE.findall(str(output or "")):
        url = raw.rstrip("),.;")
        if url in seen:
            continue
        seen.add(url)
        host = (urlparse(url).hostname or "").lower()
        if host:
            rows.append({
                "url": url,
                "domain": host[4:] if host.startswith("www.") else host,
                "source": source,
                "confidence": "unverified",
                "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "note": "Совпадение найдено инструментом; принадлежность профиля не подтверждена.",
            })
    return rows


def _search_crtsh(domain: str) -> dict[str, Any]:
    """Query the public Certificate Transparency log search endpoint."""
    response = requests.get(
        "https://crt.sh/",
        params={"q": "%." + domain, "output": "json"},
        headers={"User-Agent": "OSINT-Panel/1.0 (public CT lookup)"},
        timeout=(5, 15),
    )
    response.raise_for_status()
    payload = response.json()
    names: set[str] = set()
    for row in payload if isinstance(payload, list) else []:
        for name in str(row.get("name_value") or "").splitlines():
            clean = name.strip().lower().lstrip("*.")
            if clean == domain or clean.endswith("." + domain):
                names.add(clean)
    ordered = sorted(names)[:300]
    return {
        "success": True,
        "output": "crt.sh — найдено уникальных имён: " + str(len(ordered)) + "\\n" + "\\n".join(ordered),
        "results": ordered,
    }


def _search_wayback(domain: str) -> dict[str, Any]:
    """Query Internet Archive CDX for public historical URL captures."""
    response = requests.get(
        "https://web.archive.org/cdx/search/cdx",
        params={
            "url": domain + "/*",
            "output": "json",
            "fl": "timestamp,original,statuscode,mimetype",
            "filter": "statuscode:200",
            "collapse": "urlkey",
            "limit": "100",
        },
        headers={"User-Agent": "OSINT-Panel/1.0 (public archive lookup)"},
        timeout=(5, 20),
    )
    response.raise_for_status()
    payload = response.json()
    rows = []
    if isinstance(payload, list):
        for row in payload[1:]:
            if isinstance(row, list) and len(row) >= 4:
                rows.append({
                    "timestamp": str(row[0]),
                    "url": str(row[1]),
                    "status": str(row[2]),
                    "mimetype": str(row[3]),
                })
    lines = ["Wayback Machine — сохранённых URL: " + str(len(rows))]
    for row in rows[:100]:
        lines.append(row["timestamp"] + "  " + row["url"])
    return {"success": True, "output": "\\n".join(lines), "results": rows}


def run_unified_search(query: str, authorized: bool = False) -> dict[str, Any]:
    clean = " ".join(str(query or "").split())
    if len(clean) < 2 or len(clean) > 180:
        return {"success": False, "error": "Введите запрос длиной от 2 до 180 символов."}

    kind = classify_query(clean)
    if kind in {"email", "phone"} and authorized is not True:
        return {
            "success": False,
            "type": kind,
            "requires_authorization": True,
            "error": "Подтвердите, что это ваши данные или у вас есть разрешение на проверку.",
        }

    active_case = list_investigations().get("active_id")
    def search_local_databases() -> dict[str, Any]:
        bundle: dict[str, Any] = {"success": True, "archive": {}, "people": {"success": True, "results": []}, "errors": []}
        try:
            bundle["archive"] = search_data_center(clean[:120], limit=60)
        except Exception as exc:
            bundle["errors"].append("Локальный архив: " + type(exc).__name__)
        try:
            bundle["people"] = {
                "success": True,
                "results": [
                    {key: row.get(key) for key in ("id", "full_name", "birth_date", "age", "city", "country", "phone", "email", "updated_at")}
                    for row in list_people(investigation_id=active_case, query=clean, limit=50)
                ],
            }
        except Exception as exc:
            bundle["errors"].append("База людей: " + type(exc).__name__)
        bundle["success"] = not bundle["errors"] or bool(bundle["archive"]) or bool(bundle["people"].get("results"))
        return bundle

    jobs: dict[str, Any] = {"local-databases": search_local_databases}
    if kind == "username":
        for tool_id in _USERNAME_MODULES:
            if get_tool(tool_id) is not None:
                jobs[tool_id] = lambda tool_id=tool_id: run_tool(tool_id, {"username": clean})
    elif kind == "domain":
        domain = clean.rstrip(".").lower()
        if get_tool("domain-search") is not None:
            jobs["domain-search"] = lambda: run_tool("domain-search", {"domain": domain})
        jobs["crt.sh"] = lambda: _search_crtsh(domain)
        jobs["wayback-machine"] = lambda: _search_wayback(domain)
    elif kind == "email":
        if get_tool("google-osint") is None:
            return {"success": False, "type": kind, "error": "Модуль проверки email недоступен."}
        jobs["google-osint"] = lambda: run_tool("google-osint", {"email": clean, "authorized": True})
    elif kind == "phone":
        if get_tool("phone-lookup") is None:
            return {"success": False, "type": kind, "error": "Модуль проверки телефона недоступен."}
        jobs["phone-lookup"] = lambda: run_tool(
            "phone-lookup", {"phone": clean, "search_public": True}
        )
    else:
        tool = get_tool("phone-lookup")
        if tool is None or not callable(getattr(tool, "search_person", None)):
            return {"success": False, "type": kind, "error": "Публичный поиск по имени недоступен."}
        jobs["public-person-search"] = lambda: tool.search_person(clean, "")

    if not jobs:
        return {"success": False, "type": kind, "error": "Для этого типа запроса нет доступных модулей."}

    results: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=min(4, len(jobs))) as pool:
        futures = {pool.submit(fn): name for name, fn in jobs.items()}
        for future in as_completed(futures):
            name = futures[future]
            try:
                value = future.result()
                results[name] = value if isinstance(value, dict) else {
                    "success": False, "error": "Модуль вернул некорректный ответ."
                }
            except Exception as exc:
                results[name] = {"success": False, "error": f"{type(exc).__name__}: {str(exc)[:240]}"}

    findings: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for source, result in results.items():
        output = str(result.get("output") or "")
        candidates = _urls_from_output(output, source)
        if source == "phone-lookup":
            public = result.get("public_search") or {}
            candidates.extend({
                "url": str(item.get("url") or ""),
                "domain": str(item.get("domain") or ""),
                "title": str(item.get("title") or ""),
                "snippet": str(item.get("snippet") or ""),
                "source": str(item.get("source") or source),
                "confidence": "low",
                "observed_at": str(item.get("retrieved_at") or ""),
                "note": str(item.get("confidence_reason") or "Публичное совпадение не подтверждает владельца номера."),
            } for item in public.get("results", []) if isinstance(item, dict))
        if source == "public-person-search":
            person_search = result.get("person_search") or {}
            candidates.extend({
                "url": str(item.get("url") or ""),
                "domain": str(item.get("domain") or ""),
                "title": str(item.get("title") or ""),
                "snippet": str(item.get("snippet") or ""),
                "source": str(item.get("source") or source),
                "confidence": "low",
                "observed_at": str(item.get("retrieved_at") or ""),
                "note": "Совпадение по имени; личность не подтверждена.",
            } for item in person_search.get("results", []) if isinstance(item, dict))
        for item in candidates:
            url = item.get("url", "")
            if url.startswith(("https://", "http://")) and url not in seen_urls:
                seen_urls.add(url)
                findings.append(item)

    external_results = {key: value for key, value in results.items() if key != "local-databases"}
    completed = sum(1 for value in external_results.values() if value.get("success"))
    local_bundle = results.get("local-databases") or {}
    local_archive = local_bundle.get("archive") if isinstance(local_bundle, dict) else {}
    local_people = local_bundle.get("people") if isinstance(local_bundle, dict) else {}
    local_matches = local_archive.get("results") if isinstance(local_archive, dict) else []
    local_people_matches = local_people.get("results") if isinstance(local_people, dict) else []
    return {
        "success": completed > 0 or bool(findings) or bool(local_matches) or bool(local_people_matches),
        "type": kind,
        "query": clean,
        "modules": results,
        "summary": {
            "modules_total": len(external_results),
            "modules_completed": completed,
            "modules_failed": len(external_results) - completed,
            "unique_public_urls": len(findings),
            "unique_domains": len({item.get("domain") for item in findings if item.get("domain")}),
            "local_archive_matches": len(local_matches or []),
            "local_people_matches": len(local_people_matches or []),
        },
        "findings": findings[:500],
        "local_archive": local_archive,
        "local_people": local_people,
        "local_errors": local_bundle.get("errors", []) if isinstance(local_bundle, dict) else [],
        "notice": (
            "Результаты относятся к публичным источникам. Совпадение по имени или username "
            "не доказывает, что найденные страницы принадлежат одному человеку."
        ),
    }
