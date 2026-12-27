"""Conservative, source-attributed enrichment of corporate identity profiles.

Providers are optional and independently failure-isolated. No inferred value is
promoted to a verified registry fact without a source record.
"""
from __future__ import annotations

import html
import json
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

from .connectors.base import JsonHttpClient, ConnectorError
from .connectors.gleif import GleifConnector


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm(value):
    return re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())


def _safe_public_url(value):
    value = str(value or "").strip()
    parsed = urllib.parse.urlsplit(value if "://" in value else "https://" + value)
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    host = parsed.hostname.lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal", ".test")):
        return None
    try:
        ip = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)[0][4][0]
        import ipaddress
        if not ipaddress.ip_address(ip).is_global:
            return None
    except (OSError, ValueError, IndexError):
        return None
    return urllib.parse.urlunsplit(("https", parsed.netloc, parsed.path or "/", parsed.query, ""))


class _MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.title = False
        self.title_parts = []
        self.jsonld = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag.lower() == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").lower()
            value = attrs.get("content")
            if key and value:
                self.meta[key] = value.strip()
        elif tag.lower() == "title":
            self.title = True
        elif tag.lower() == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self._capture_jsonld = True
            self._jsonld_parts = []
        else:
            self._capture_jsonld = getattr(self, "_capture_jsonld", False)

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.title = False
        elif tag.lower() == "script" and getattr(self, "_capture_jsonld", False):
            raw = "".join(getattr(self, "_jsonld_parts", []))
            try:
                self.jsonld.append(json.loads(raw))
            except (ValueError, TypeError):
                pass
            self._capture_jsonld = False

    def handle_data(self, data):
        if self.title:
            self.title_parts.append(data)
        if getattr(self, "_capture_jsonld", False):
            self._jsonld_parts.append(data)


def _fetch_website(url):
    safe = _safe_public_url(url)
    if not safe:
        raise ConnectorError("Website URL is not a valid public HTTPS address.")
    request = urllib.request.Request(
        safe, headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0", "Accept": "text/html"}
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type.lower():
                raise ConnectorError("Website did not return HTML.")
            raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise ConnectorError("Website response exceeded 1 MB.")
            charset = response.headers.get_content_charset() or "utf-8"
            text = raw.decode(charset, errors="replace")
            final_url = response.geturl()
    except (urllib.error.URLError, TimeoutError, UnicodeError) as exc:
        raise ConnectorError("Website request failed: " + type(exc).__name__) from exc
    parser = _MetadataParser()
    parser.feed(text[:1_000_000])
    fields = {}
    description = parser.meta.get("description") or parser.meta.get("og:description")
    title = parser.meta.get("og:site_name") or (html.unescape(" ".join(parser.title_parts)).strip() if parser.title_parts else "")
    if title:
        fields["brand_name"] = title[:250]
    if description:
        fields["description"] = html.unescape(description)[:2000]
    for node in parser.jsonld:
        nodes = node if isinstance(node, list) else node.get("@graph", [node]) if isinstance(node, dict) else []
        for item in nodes:
            if not isinstance(item, dict):
                continue
            kind = item.get("@type")
            kinds = kind if isinstance(kind, list) else [kind]
            if any(str(x).lower() in {"organization", "corporation", "localbusiness"} for x in kinds):
                if item.get("legalName"):
                    fields.setdefault("legal_name", str(item["legalName"])[:250])
                if item.get("name"):
                    fields.setdefault("brand_name", str(item["name"])[:250])
                if item.get("description"):
                    fields.setdefault("description", str(item["description"])[:2000])
                if item.get("industry"):
                    fields.setdefault("industry", str(item["industry"])[:250])
                if item.get("vatID"):
                    fields.setdefault("vat_number", str(item["vatID"])[:100])
                identifier = item.get("identifier")
                identifiers = identifier if isinstance(identifier, list) else [identifier]
                for identifier_item in identifiers:
                    if isinstance(identifier_item, dict) and identifier_item.get("value"):
                        identifier_label = str(identifier_item.get("propertyID") or "").lower()
                        if any(term in identifier_label for term in ("company", "registration", "enterprise", "registry")):
                            fields.setdefault("registration_number", str(identifier_item["value"])[:120])
                            fields.setdefault("company_code", str(identifier_item["value"])[:120])
                address = item.get("address")
                if isinstance(address, dict):
                    address_parts = [address.get(key) for key in ("streetAddress", "postalCode", "addressLocality", "addressCountry")]
                    if any(address_parts):
                        fields.setdefault("registered_address", ", ".join(str(part) for part in address_parts if part)[:500])
                if item.get("foundingDate"):
                    fields.setdefault("founded", str(item["foundingDate"])[:30])
                if item.get("url"):
                    fields.setdefault("website", str(item["url"])[:500])
    fields.setdefault("website", final_url)
    return fields, final_url


def _gleif_candidate(name, jurisdiction=None):
    payload = GleifConnector().search_legal_entities(name, page_size=20)
    data = payload.get("data") or []
    exact = []
    for item in data:
        attrs = item.get("attributes") or {}
        entity = attrs.get("entity") or {}
        legal = entity.get("legalName") or {}
        legal_name = legal.get("name") if isinstance(legal, dict) else legal
        if _norm(legal_name) == _norm(name):
            exact.append(item)
    if jurisdiction:
        j = str(jurisdiction).lower()
        exact = [x for x in exact if str((((x.get("attributes") or {}).get("entity") or {}).get("jurisdiction") or "")).lower() in {j, j[:2]}] or exact
    if len(exact) != 1:
        return None, "No unique exact-name GLEIF match."
    item = exact[0]
    attrs = item.get("attributes") or {}
    entity = attrs.get("entity") or {}
    registration = attrs.get("registration") or {}
    address = entity.get("legalAddress") or {}
    legal = entity.get("legalName") or {}
    legal_form = entity.get("legalForm") or {}
    fields = {}
    if isinstance(legal, dict) and legal.get("name"):
        fields["legal_name"] = legal["name"]
    if isinstance(legal_form, dict) and legal_form.get("other"):
        fields["legal_form"] = legal_form["other"]
    if registration.get("registeredAs"):
        fields["registration_number"] = registration["registeredAs"]
        fields["company_code"] = registration["registeredAs"]
    if entity.get("jurisdiction"):
        fields["jurisdiction"] = entity["jurisdiction"]
    if entity.get("status"):
        fields["registration_status"] = entity["status"]
    if address:
        parts = [address.get(k) for k in ("addressLines", "city", "region", "postalCode", "country")]
        fields["registered_address"] = ", ".join(str(p) for p in parts if p)
        fields["country"] = address.get("country")
    lei = item.get("id")
    return {
        "name": "GLEIF — Global Legal Entity Identifier Foundation",
        "url": "https://search.gleif.org/#/record/" + urllib.parse.quote(str(lei or "")),
        "excerpt": "Exact legal-name match in the public LEI register; fields are limited to data returned by the matched record.",
        "status": "global_lei_registry",
        "fields": fields,
    }, None


def _opencorporates_candidate(name, jurisdiction=None, registration=None):
    token = os.environ.get("OPENCORPORATES_API_TOKEN", "").strip()
    if not token:
        return None, "OPENCORPORATES_API_TOKEN is not configured."
    if jurisdiction and registration:
        url = "https://api.opencorporates.com/v0.4/companies/" + urllib.parse.quote(jurisdiction.lower()) + "/" + urllib.parse.quote(registration)
    else:
        query = urllib.parse.urlencode({"q": name, "api_token": token, "per_page": 10})
        url = "https://api.opencorporates.com/v0.4/companies/search?" + query
    if "?" not in url:
        url += "?" + urllib.parse.urlencode({"api_token": token})
    payload = JsonHttpClient(timeout=12).get_json(url)
    results = (((payload.get("results") or {}).get("companies")) or [])
    matches = []
    for result in results:
        company = result.get("company") or {}
        if registration and str(company.get("company_number") or "") == str(registration):
            matches.append(company)
        elif _norm(company.get("name")) == _norm(name):
            matches.append(company)
    if len(matches) != 1:
        return None, "OpenCorporates did not return one unambiguous exact match."
    company = matches[0]
    fields = {
        key: company.get(source_key) for key, source_key in {
            "legal_name": "name", "registration_number": "company_number",
            "registration_status": "current_status", "registration_date": "incorporation_date",
            "legal_form": "company_type", "registered_address": "registered_address_in_full",
            "jurisdiction": "jurisdiction_code",
        }.items() if company.get(source_key)
    }
    source_url = company.get("opencorporates_url") or (
        "https://opencorporates.com/companies/" + str(company.get("jurisdiction_code") or "") + "/" + str(company.get("company_number") or "")
    )
    return {
        "name": "OpenCorporates — агрегатор регистрационных данных",
        "url": source_url,
        "excerpt": "Точное совпадение юридического названия или регистрационного номера; требуется сверка с национальным реестром.",
        "status": "registry_aggregator",
        "fields": fields,
    }, None


def enrich_company_profile(company_name, identity=None, website=None):
    """Collect conservative identity fields and field-level source evidence."""
    identity = dict(identity or {})
    company_name = str(company_name or "").strip()
    if not company_name:
        raise ValueError("Company name is required.")
    domain = website or identity.get("website") or identity.get("domain")
    sources, errors, merged = [], [], {}
    field_evidence = {}

    def add_source(source):
        sources.append(source)
        for key, value in (source.get("fields") or {}).items():
            if value is None or value == "":
                continue
            if key not in merged:
                merged[key] = value
            field_evidence.setdefault(key, []).append({
                "source": source["name"], "url": source["url"], "status": source["status"],
                "excerpt": source["excerpt"], "value": value,
                "conflicts_with_existing": key in identity and identity.get(key) not in (None, "", value)
            })

    if domain:
        try:
            fields, final_url = _fetch_website(domain)
            add_source({
                "name": "Официальный сайт компании (метаданные и Schema.org)",
                "url": final_url,
                "excerpt": "Извлечены только публичные метаданные страницы и структурированные сведения Organization; не считаются регистрационным подтверждением.",
                "status": "company_published",
                "fields": fields,
            })
        except Exception as exc:
            errors.append({"source": "company_website", "error": str(exc)[:300]})

    jurisdiction = identity.get("jurisdiction") or identity.get("country_code")
    registration = identity.get("registration_number") or identity.get("company_number")
    try:
        source, error = _gleif_candidate(identity.get("legal_name") or company_name, jurisdiction)
        if source:
            add_source(source)
        elif error:
            errors.append({"source": "GLEIF", "error": error})
    except Exception as exc:
        errors.append({"source": "GLEIF", "error": str(exc)[:300]})

    try:
        source, error = _opencorporates_candidate(
            identity.get("legal_name") or company_name, jurisdiction, registration
        )
        if source:
            add_source(source)
        elif error:
            errors.append({"source": "OpenCorporates", "error": error})
    except Exception as exc:
        errors.append({"source": "OpenCorporates", "error": str(exc)[:300]})

    # Existing known facts are never overwritten by a lower-authority source.
    merged_identity = dict(identity)
    for key, value in merged.items():
        if merged_identity.get(key) in (None, ""):
            merged_identity[key] = value
    previous_evidence = identity.get("field_evidence") if isinstance(identity.get("field_evidence"), dict) else {}
    for key, records in previous_evidence.items():
        field_evidence.setdefault(key, [])
        known_urls = {str(item.get("url") or "") for item in field_evidence[key] if isinstance(item, dict)}
        field_evidence[key].extend(item for item in records if isinstance(item, dict) and str(item.get("url") or "") not in known_urls)
    merged_identity["field_evidence"] = field_evidence
    previous_sources = identity.get("profile_sources") if isinstance(identity.get("profile_sources"), list) else []
    current_sources = [
        {key: source.get(key) for key in ("name", "url", "excerpt", "status")}
        for source in sources
    ]
    seen_source_urls = {str(item.get("url") or "") for item in current_sources}
    merged_identity["profile_sources"] = current_sources + [
        item for item in previous_sources
        if isinstance(item, dict) and str(item.get("url") or "") not in seen_source_urls
    ]
    return {
        "identity": merged_identity,
        "sources": [{
            "name": source["name"], "url": source["url"], "ok": True,
            "results": [{
                "name": company_name, "url": source["url"], "excerpt": source["excerpt"],
                "description": source["excerpt"], "attributes": source.get("fields") or {},
                "verification_status": "unverified",
            }]
        } for source in sources],
        "errors": errors,
        "sources_checked": len(sources) + len(errors),
        "fields_added": sorted(k for k in merged if not identity.get(k)),
    }
