"""Пассивная проверка IP через публичный RDAP endpoint."""
from __future__ import annotations

import ipaddress
import json
import socket
import urllib.error
import urllib.request
from typing import Any

from tools.base import ToolBase

RDAP_URL = "https://rdap.org/ip/"


def _team_cymru_lookup(ip: str) -> dict[str, str]:
    """Free community BGP origin ASN lookup; one request, no account or API key."""
    with socket.create_connection(("whois.cymru.com", 43), timeout=5) as connection:
        connection.settimeout(5)
        connection.sendall(f" -v {ip}\r\n".encode("ascii"))
        chunks = []
        total = 0
        while total < 8192:
            chunk = connection.recv(min(2048, 8192 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    response = b"".join(chunks).decode("utf-8", errors="replace")
    for line in response.splitlines():
        columns = [item.strip() for item in line.split("|")]
        if len(columns) >= 7 and columns[0].isdigit():
            return {
                "asn": "AS" + columns[0],
                "bgp_prefix": columns[2],
                "country": columns[3],
                "registry": columns[4],
                "allocated": columns[5],
                "name": columns[6],
            }
    return {}


def _internetdb_lookup(ip: str) -> dict[str, Any]:
    """Free, keyless Shodan InternetDB lookup (non-commercial use only)."""
    request = urllib.request.Request(
        "https://internetdb.shodan.io/" + ip,
        headers={"Accept": "application/json", "User-Agent": "OSINT-Panel/4.2"},
    )
    try:
        with urllib.request.urlopen(request, timeout=7) as response:
            payload = json.loads(response.read(512_000).decode("utf-8", errors="replace"))
            return payload if isinstance(payload, dict) else {}
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {}
        if exc.code == 429:
            return {"_error": "rate_limited"}
        return {"_error": f"http_{exc.code}"}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return {"_error": "unavailable"}


class ToolIPRDAP(ToolBase):
    @property
    def tool_id(self) -> str:
        return "ip-rdap"

    @property
    def name(self) -> str:
        return "IP / RDAP"

    @property
    def description(self) -> str:
        return "Пассивная информация о публичном IP: сеть, организация, страна и даты регистрации (RDAP)."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        raw_ip = str(params.get("ip") or "").strip()
        try:
            address = ipaddress.ip_address(raw_ip)
        except ValueError:
            return {"success": False, "error": "Введите корректный IPv4 или IPv6 адрес."}
        if not address.is_global:
            return {"success": False, "error": "Для защиты приватности принимаются только публичные IP-адреса."}

        request = urllib.request.Request(
            RDAP_URL + address.compressed,
            headers={"Accept": "application/rdap+json", "User-Agent": "OSINT-Panel/4.2"},
        )
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                payload = json.loads(response.read(1_000_000).decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            return {"success": False, "error": f"RDAP вернул HTTP {exc.code}."}
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return {"success": False, "error": f"Не удалось получить RDAP-данные: {str(exc)[:180]}"}

        events = payload.get("events") or []
        dates = {}
        for event in events:
            action = str(event.get("eventAction") or "").lower()
            if action in {"registration", "last changed", "expiration"}:
                dates[action] = event.get("eventDate", "—")

        cidr_entries = []
        for item in payload.get("cidr0_cidrs") or []:
            if isinstance(item, dict):
                prefix = item.get("v4prefix") or item.get("v6prefix")
                length = item.get("length")
                if prefix and length is not None:
                    cidr_entries.append(f"{prefix}/{length}")
        entities = payload.get("entities") or []
        organizations = []
        for entity in entities:
            for item in entity.get("vcardArray", [None, []])[1] if isinstance(entity.get("vcardArray"), list) and len(entity["vcardArray"]) > 1 else []:
                if len(item) > 3 and item[0] == "fn" and item[3]:
                    organizations.append(str(item[3]))

        lines = [
            f"IP: {address.compressed}",
            f"Версия: IPv{address.version}",
            f"Сеть: {payload.get('startAddress', '—')} – {payload.get('endAddress', '—')}",
            f"CIDR: {', '.join(cidr_entries) or '—'}",
            f"Название сети: {payload.get('name') or '—'}",
            f"Тип: {payload.get('type') or '—'}",
            f"Страна: {payload.get('country') or '—'}",
            f"Организация: {', '.join(dict.fromkeys(organizations)) or 'не указана'}",
            f"Регистрация: {dates.get('registration', '—')}",
            f"Изменено: {dates.get('last changed', '—')}",
            "Источник: RDAP",
        ]
        # Team Cymru is a free community BGP lookup. Its failure must not
        # invalidate the authoritative RDAP result.
        try:
            asn = _team_cymru_lookup(address.compressed)
        except (OSError, TimeoutError, socket.timeout):
            asn = {}
        if asn:
            lines.extend([
                f"ASN: {asn.get('asn', '—')}",
                f"BGP-префикс: {asn.get('bgp_prefix', '—')}",
                f"ASN-страна: {asn.get('country', '—')}",
                f"ASN-реестр: {asn.get('registry', '—')}",
                f"ASN-регистрация: {asn.get('allocated', '—')}",
                f"ASN-организация: {asn.get('name', '—')}",
                "Источник ASN: Team Cymru IP-to-ASN Mapping",
            ])
        else:
            lines.append("ASN: недоступно (Team Cymru)")

        internetdb = _internetdb_lookup(address.compressed)
        if internetdb.get("_error") == "rate_limited":
            lines.append("InternetDB: временный лимит запросов")
        elif internetdb.get("_error"):
            lines.append("InternetDB: источник временно недоступен")
        elif internetdb:
            ports = sorted({int(port) for port in internetdb.get("ports", []) if str(port).isdigit()})
            hostnames = [str(item) for item in internetdb.get("hostnames", []) if item]
            tags = [str(item) for item in internetdb.get("tags", []) if item]
            cpes = [str(item) for item in internetdb.get("cpes", []) if item]
            vulns = sorted({str(item).upper() for item in internetdb.get("vulns", []) if item})
            lines.extend([
                "InternetDB-порты: " + (", ".join(map(str, ports)) or "—"),
                "InternetDB-hostnames: " + (", ".join(hostnames[:20]) or "—"),
                "InternetDB-теги: " + (", ".join(tags[:20]) or "—"),
                "InternetDB-CPE: " + (", ".join(cpes[:20]) or "—"),
                "InternetDB-CVE: " + (", ".join(vulns[:30]) or "—"),
                "Источник InternetDB: Shodan InternetDB (бесплатно, некоммерческое использование)",
            ])
        else:
            lines.append("InternetDB: данных нет для этого IP")
        return {"success": True, "output": "\n".join(lines), "source": "RDAP + Team Cymru + InternetDB"}
