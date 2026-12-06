"""Bounded adapter for the vendored Photon crawler."""
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from tools.base import ToolBase

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_PHOTON_ROOT = _PROJECT_ROOT / "third_party" / "photon"
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".bmp", ".ico", ".tif", ".tiff"}
_DOCUMENT_EXTS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".xml", ".txt", ".rtf", ".odt", ".ppt", ".pptx"}


def _target_url(raw: str) -> tuple[str | None, str | None]:
    value = str(raw or "").strip()
    if not value or any(ch.isspace() for ch in value):
        return None, "Введите корректный домен или URL."
    candidate = value if "://" in value else "https://" + value
    try:
        parsed = urlsplit(candidate)
        host = (parsed.hostname or "").rstrip(".").lower()
        port = parsed.port
    except ValueError:
        return None, "Некорректный URL."
    if parsed.scheme not in {"http", "https"} or not host or parsed.username or parsed.password:
        return None, "Разрешены только публичные HTTP/HTTPS сайты."
    if port not in {None, 80, 443}:
        return None, "Нестандартные порты для обхода не разрешены."
    try:
        ipaddress.ip_address(host)
        return None, "Укажите доменное имя, а не IP-адрес."
    except ValueError:
        pass
    if "." not in host or len(host) > 253:
        return None, "Некорректное доменное имя."
    try:
        resolved = socket.getaddrinfo(host, port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError:
        return None, "Не удалось разрешить домен через DNS."
    addresses = {item[4][0] for item in resolved}
    if not addresses:
        return None, "Домен не разрешается в публичный IP."
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            return None, "DNS вернул некорректный IP-адрес."
        if not ip.is_global:
            return None, "Обход локальных, частных и служебных адресов запрещён."
    path = parsed.path or "/"
    return urlunsplit((parsed.scheme, parsed.netloc, path, parsed.query, "")), None


def _unique(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    return sorted({str(item).strip() for item in values if str(item).strip()})


def _format_output(sections: dict[str, list[str]]) -> str:
    labels = [
        ("pages", "Внутренние страницы"),
        ("external", "Внешние ссылки (не обходились)"),
        ("images", "Изображения"),
        ("documents", "Документы и файлы"),
        ("scripts", "JavaScript"),
        ("endpoints", "JavaScript endpoints"),
        ("custom", "Совпадения пользовательского regex"),
        ("emails", "Публичные email"),
        ("intel", "Дополнительные публичные индикаторы"),
        ("social_links", "Ссылки на социальные платформы"),
        ("cloud_storage", "Публичные cloud-storage ссылки"),
        ("subdomains", "Обнаруженные поддомены"),
        ("robots", "Пути из robots.txt"),
        ("parameters", "URL с параметрами"),
    ]
    lines = ["Photon — результаты обхода сайта"]
    for key, label in labels:
        values = sections.get(key, [])
        lines.extend(["", f"{label}: {len(values)}"])
        lines.extend(values[:500])
        if len(values) > 500:
            lines.append(f"... ещё {len(values) - 500}")
    return "\n".join(lines)


class ToolPhotonCrawler(ToolBase):
    @property
    def tool_id(self) -> str:
        return "photon-crawler"

    @property
    def name(self) -> str:
        return "Photon — обход сайта"

    @property
    def description(self) -> str:
        return "Ограниченный обход публичного сайта: страницы, URL, изображения, файлы, JS endpoints и email."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        url, error = _target_url(str(params.get("domain") or params.get("url") or ""))
        if error:
            return {"success": False, "error": error}
        if not (_PHOTON_ROOT / "photon.py").is_file():
            return {"success": False, "error": "Исходники Photon не найдены в third_party/photon."}

        depth = max(1, min(3, int(params.get("max_depth") or 2)))
        max_pages = max(1, min(120, int(params.get("max_pages") or 80)))
        delay = max(0.5, min(3.0, float(params.get("delay") or 0.6)))
        timeout = max(5, min(15, int(params.get("request_timeout") or 10)))

        with tempfile.TemporaryDirectory(prefix="osint-photon-") as output_dir:
            custom_regex = str(params.get("regex") or "").strip()
            if len(custom_regex) > 200:
                return {"success": False, "error": "Пользовательское регулярное выражение слишком длинное (максимум 200 символов)."}
            if custom_regex:
                try:
                    re.compile(custom_regex)
                except re.error as exc:
                    return {"success": False, "error": f"Некорректное регулярное выражение: {exc}"}

            command = [
                sys.executable, str(_PHOTON_ROOT / "photon.py"),
                "--url", url,
                "--level", str(depth),
                "--threads", "2",
                "--delay", str(delay),
                "--timeout", str(timeout),
                "--max-pages", str(max_pages),
                "--output", output_dir,
                "--export", "json",
            ]
            if custom_regex:
                command.extend(["--regex", custom_regex])
            if params.get("wayback") is True:
                command.append("--wayback")
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            try:
                proc = subprocess.run(
                    command, cwd=str(_PHOTON_ROOT), env=env,
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=360, check=False,
                )
            except subprocess.TimeoutExpired:
                return {"success": False, "error": "Photon превысил лимит времени 6 минут. Уменьшите глубину или число страниц."}
            except OSError as exc:
                return {"success": False, "error": f"Не удалось запустить Photon: {type(exc).__name__}"}

            export_path = Path(output_dir) / "exported.json"
            if not export_path.is_file():
                detail = (proc.stderr or proc.stdout or "Photon не создал файл результатов.")[-2500:]
                return {"success": False, "error": detail.strip()}
            try:
                raw = json.loads(export_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return {"success": False, "error": "Photon создал некорректный JSON-отчёт."}

        files = _unique(raw.get("files"))
        images = [item for item in files if Path(urlsplit(item).path).suffix.lower() in _IMAGE_EXTS]
        documents = [item for item in files if Path(urlsplit(item).path).suffix.lower() in _DOCUMENT_EXTS]
        intel = _unique(raw.get("intel"))
        forbidden_intel = ("CREDIT_CARD", "MD5", "SHA1", "SHA256", "SHA512", "YARA_PARSE")
        safe_intel = [item for item in intel if not any(marker in item.upper() for marker in forbidden_intel)]
        emails = set()
        for item in safe_intel:
            emails.update(re.findall(r"(?i)[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", item))
        internal = _unique(raw.get("internal"))
        external = _unique(raw.get("external"))
        scripts = _unique(raw.get("scripts"))
        endpoints = _unique(raw.get("endpoints"))
        custom = _unique(raw.get("custom"))
        robots = _unique(raw.get("robots"))
        parameters = sorted(set(_unique(raw.get("fuzzable")) + [item for item in internal if urlsplit(item).query]))
        root_host = (urlsplit(url).hostname or "").lower()
        subdomains = set()
        social_hosts = {"facebook.com", "instagram.com", "github.com", "youtube.com", "linkedin.com", "x.com", "twitter.com", "t.me"}
        social_links = []
        cloud_storage = []
        for item in internal + external:
            host = (urlsplit(item).hostname or "").lower()
            if host.endswith("." + root_host):
                subdomains.add(host)
            if any(host == candidate or host.endswith("." + candidate) for candidate in social_hosts):
                social_links.append(item)
            if host.endswith("s3.amazonaws.com") or host == "storage.googleapis.com" or host.endswith(".blob.core.windows.net"):
                cloud_storage.append(item)
        sections = {
            "pages": internal,
            "external": external,
            "images": images,
            "documents": documents,
            "files": files,
            "scripts": scripts,
            "endpoints": endpoints,
            "custom": custom,
            "emails": sorted(emails),
            "intel": safe_intel,
            "social_links": _unique(social_links),
            "cloud_storage": _unique(cloud_storage),
            "subdomains": sorted(subdomains),
            "robots": robots,
            "parameters": parameters,
        }
        output = _format_output(sections)
        if proc.returncode and not any(sections.values()):
            return {"success": False, "error": (proc.stderr or proc.stdout or "Photon завершился с ошибкой.")[-2500:]}
        return {
            "success": True,
            "output": output,
            "sections": sections,
            "summary": {key: len(value) for key, value in sections.items()},
            "returncode": proc.returncode,
        }


__all__ = ["ToolPhotonCrawler"]
