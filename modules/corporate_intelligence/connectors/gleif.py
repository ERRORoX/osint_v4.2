"""GLEIF public LEI records and Level 2 relationship lookups."""
from __future__ import annotations
from urllib.parse import quote
from .base import JsonHttpClient

class GleifConnector:
    base_url = "https://api.gleif.org/api/v1"
    def __init__(self, client: JsonHttpClient | None = None):
        self.client = client or JsonHttpClient()

    def search_legal_entities(self, name: str, page_size: int = 20) -> dict:
        size = max(1, min(int(page_size), 50))
        url = f"{self.base_url}/lei-records?filter[entity.legalName]={quote(name)}&page[size]={size}"
        return self.client.get_json(url)

    def search_relationships(self, lei: str, page_size: int = 50) -> dict:
        size = max(1, min(int(page_size), 100))
        url = f"{self.base_url}/lei-records/{quote(lei)}/direct-parent-relationship?include=direct-parent&page[size]={size}"
        return self.client.get_json(url)
