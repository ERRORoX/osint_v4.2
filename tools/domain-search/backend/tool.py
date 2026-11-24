"""ToolBase adapter for the canonical Domain Search module."""
from __future__ import annotations

import importlib.util
import requests
from pathlib import Path
from typing import Any

from tools.base import ToolBase

_DOMAIN_LOGIC_FILE = Path(__file__).resolve().parent / "domain_search.py"
_DOMAIN_SPEC = importlib.util.spec_from_file_location("_osint_domain_search_logic", _DOMAIN_LOGIC_FILE)
if _DOMAIN_SPEC is None or _DOMAIN_SPEC.loader is None:
    raise ImportError(f"Cannot load domain search logic from {_DOMAIN_LOGIC_FILE}")
DOMAIN_MODULE = importlib.util.module_from_spec(_DOMAIN_SPEC)
_DOMAIN_SPEC.loader.exec_module(DOMAIN_MODULE)


class ToolDomainSearch(ToolBase):
    @property
    def tool_id(self) -> str:
        return "domain-search"

    @property
    def name(self) -> str:
        return "Поиск по домену"

    @property
    def description(self) -> str:
        return "Информация по домену: WHOIS, DNS, SSL-сертификат, поддомены (crt.sh)."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        raw_domain = params.get("domain") or ""
        domain = DOMAIN_MODULE._normalize_domain(str(raw_domain))
        valid, error = DOMAIN_MODULE._validate_domain(domain)
        if not valid:
            return {"success": False, "error": error or "Некорректный домен."}
        try:
            result = DOMAIN_MODULE.run_domain_search(domain)
        except Exception as exc:
            return {"success": False, "error": str(exc)[:300]}
        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error") or "Ошибка поиска домена.",
                "output": result.get("output") or "",
            }
        output = result.get("output") or ""
        sections = result.get("sections") or {}

        # Free public archive source. Only the normalized domain is sent to
        # the fixed Internet Archive endpoint; no arbitrary URL is fetched.
        try:
            archive_response = requests.get(
                "https://web.archive.org/cdx/search/cdx",
                params={
                    "url": domain + "/*",
                    "output": "json",
                    "fl": "timestamp,original,statuscode,mimetype",
                    "filter": "statuscode:200",
                    "collapse": "urlkey",
                    "limit": "60",
                },
                headers={"User-Agent": "OSINT-Panel/1.0 (public archive lookup)"},
                timeout=(5, 15),
            )
            archive_response.raise_for_status()
            archive_payload = archive_response.json()
            archive_rows = []
            if isinstance(archive_payload, list):
                for row in archive_payload[1:]:
                    if isinstance(row, list) and len(row) >= 4:
                        archive_rows.append({
                            "timestamp": str(row[0]),
                            "url": str(row[1]),
                            "status": str(row[2]),
                            "mimetype": str(row[3]),
                        })
            sections["wayback"] = {"success": True, "count": len(archive_rows), "results": archive_rows}
            output += "\\n\\nWayback Machine — архивных URL: " + str(len(archive_rows))
            output += "".join("\\n" + item["timestamp"] + "  " + item["url"] for item in archive_rows)
        except Exception as exc:
            sections["wayback"] = {"success": False, "error": type(exc).__name__}
            output += "\\n\\nWayback Machine: источник временно недоступен (" + type(exc).__name__ + ")."

        return {
            "success": True,
            "output": output,
            "sections": sections,
        }


__all__ = ["ToolDomainSearch", "DOMAIN_MODULE"]
