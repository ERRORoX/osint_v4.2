"""Passive URL discovery adapter for gau (lc/gau)."""
from __future__ import annotations

import re
import shutil
import subprocess
from typing import Any

from tools.base import ToolBase

_DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$",
    re.I,
)


def _normalize(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"^https?://", "", text)
    text = text.split("/", 1)[0].split("?", 1)[0].rstrip(".")
    return text


class ToolGau(ToolBase):
    @property
    def tool_id(self) -> str:
        return "gau"

    @property
    def name(self) -> str:
        return "gau — архивные URL"

    @property
    def description(self) -> str:
        return "Пассивный поиск URL из публичных архивов и индексов."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        domain = _normalize(params.get("domain"))
        if not _DOMAIN_RE.fullmatch(domain):
            return {"success": False, "error": "Укажите корректный домен, например example.com."}

        binary = shutil.which("gau")
        use_getallurls = False
        if not binary:
            binary = shutil.which("getallurls")
            use_getallurls = bool(binary)
        if not binary:
            return {
                "success": False,
                "error": "gau/getallurls не установлен. В Kali пакет называется getallurls; установите его через Settings → Зависимости.",
            }

        command = [binary, "-subs", domain] if use_getallurls else [binary, "--subs", "--threads", "2", domain]
        try:
            proc = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "gau превысил лимит времени 120 секунд."}
        except OSError as exc:
            return {"success": False, "error": f"Не удалось запустить gau: {type(exc).__name__}"}

        urls = sorted(
            {
                line.strip()
                for line in (proc.stdout or "").splitlines()
                if line.strip().startswith(("http://", "https://"))
            }
        )
        output = "\n".join(urls) if urls else (proc.stderr or "Публичные архивные URL не найдены.").strip()
        return {
            "success": proc.returncode == 0,
            "output": output,
            "count": len(urls),
            "passive": True,
        }
