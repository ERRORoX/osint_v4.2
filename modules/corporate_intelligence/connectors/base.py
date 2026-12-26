"""Bounded JSON HTTP client for public, unauthenticated or tokenized APIs."""
from __future__ import annotations
import json
import urllib.error
import urllib.request

class ConnectorError(RuntimeError):
    pass

class JsonHttpClient:
    def __init__(self, timeout: float = 12.0, max_bytes: int = 2_000_000, user_agent: str = "OSINT-Panel-Corporate-Intelligence/1.0"):
        self.timeout = max(2.0, min(float(timeout), 30.0))
        self.max_bytes = max(1024, min(int(max_bytes), 5_000_000))
        self.user_agent = user_agent

    def get_json(self, url: str, *, headers: dict[str, str] | None = None) -> dict:
        if not url.startswith("https://"):
            raise ConnectorError("Only HTTPS provider endpoints are allowed.")
        request_headers = {"Accept": "application/json", "User-Agent": self.user_agent}
        request_headers.update(headers or {})
        request = urllib.request.Request(url, headers=request_headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read(self.max_bytes + 1)
                if len(raw) > self.max_bytes:
                    raise ConnectorError("Provider response exceeded the configured size limit.")
                payload = json.loads(raw.decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, UnicodeError, json.JSONDecodeError) as exc:
            raise ConnectorError(f"Provider request failed: {type(exc).__name__}") from exc
        if not isinstance(payload, dict):
            raise ConnectorError("Provider returned an unexpected JSON shape.")
        return payload
