"""OSINT Panel adapter for the native SpiderFoot scan engine."""
from __future__ import annotations

from typing import Any

from tools.base import ToolBase
from spiderfoot_manager import run_spiderfoot_sync


class ToolSpiderFoot(ToolBase):
    @property
    def tool_id(self) -> str:
        return "spiderfoot"

    @property
    def name(self) -> str:
        return "SpiderFoot"

    @property
    def description(self) -> str:
        return "Модульная OSINT-разведка по доменам, IP, email, телефонам, именам и username."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            result = run_spiderfoot_sync(params)
            if not result.get("success"):
                return {
                    "success": False,
                    "error": result.get("error") or "Сканирование SpiderFoot завершилось с ошибкой.",
                    "scan_id": result.get("scan_id"),
                    "summary": result.get("summary", {}),
                }
            return {
                "success": True,
                "scan_id": result.get("scan_id"),
                "status": result.get("status"),
                "events": result.get("events", []),
                "summary": result.get("summary", {}),
                "output": result.get("output", "[]"),
            }
        except (ValueError, RuntimeError) as exc:
            return {"success": False, "error": str(exc)}
