"""GeoHunter tool API with central Data Center persistence."""
from __future__ import annotations

from typing import Any

from .registry import run_tool as _run_tool
from ...db.graph_store import list_investigations
from ...db.run_recorder import record_tool_run


def run_tool(tool_id: str, params: dict[str, Any]) -> dict[str, Any]:
    """Run a GeoHunter tool and retain its completed request/response."""
    investigation_id = list_investigations().get("active_id")
    result = _run_tool(tool_id, params)
    if isinstance(result, dict) and not result.get("started"):
        try:
            record_tool_run(
                tool_id,
                params,
                result if result.get("success") else None,
                result.get("error"),
                investigation_id=investigation_id,
            )
        except Exception:
            import logging
            logging.getLogger(__name__).exception("Could not persist GeoHunter run: %s", tool_id)
    return result


__all__ = ["run_tool"]
