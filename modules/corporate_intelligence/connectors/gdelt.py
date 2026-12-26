"""GDELT DOC 2.0 public news search adapter."""
from __future__ import annotations
from urllib.parse import urlencode
from .base import JsonHttpClient

class GdeltConnector:
    endpoint = "https://api.gdeltproject.org/api/v2/doc/doc"
    def __init__(self, client: JsonHttpClient | None = None):
        self.client = client or JsonHttpClient(timeout=15)

    def search(self, query: str, *, timespan: str = "12m", max_records: int = 50) -> dict:
        params = urlencode({"query": query, "mode": "ArtList", "format": "json",
                            "timespan": timespan, "maxrecords": max(1, min(int(max_records), 250)),
                            "sort": "HybridRel"})
        return self.client.get_json(self.endpoint + "?" + params)
