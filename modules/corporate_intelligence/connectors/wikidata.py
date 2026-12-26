"""Wikidata entity lookup via its public API."""
from __future__ import annotations
from urllib.parse import urlencode
from .base import JsonHttpClient

class WikidataConnector:
    endpoint = "https://www.wikidata.org/w/api.php"
    def __init__(self, client: JsonHttpClient | None = None):
        self.client = client or JsonHttpClient(timeout=15)

    def search_entities(self, query: str, limit: int = 10) -> dict:
        params = urlencode({"action": "wbsearchentities", "search": query, "language": "en",
                            "format": "json", "limit": max(1, min(int(limit), 50))})
        return self.client.get_json(self.endpoint + "?" + params)
