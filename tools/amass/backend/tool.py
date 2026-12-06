"""Passive Amass enumeration adapter."""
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
    return text.split("/", 1)[0].split("?", 1)[0].rstrip(".")


class ToolAmass(ToolBase):
    @property
    def tool_id(self) -> str:
        return "amass"

    @property
    def name(self) -> str:
        return "Amass — пассивная разведка"

    @property
    def description(self) -> str:
        return "Пассивное обнаружение поддоменов и связанных доменных имён."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        domain = _normalize(params.get("domain"))
        if not _DOMAIN_RE.fullmatch(domain):
            return {"success": False, "error": "Укажите корректный домен, например example.com."}
        binary = shutil.which("amass")
        if not binary:
            return {"success": False, "error": "Amass не установлен. Установите официальный бинарный файл OWASP Amass."}
        try:
            proc = subprocess.run(
                [binary, "enum", "-passive", "-d", domain, "-timeout", "2"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=150,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Amass превысил лимит времени 150 секунд."}
        except OSError as exc:
            return {"success": False, "error": f"Не удалось запустить Amass: {type(exc).__name__}"}
        values = sorted({
            line.strip().lower()
            for line in (proc.stdout or "").splitlines()
            if _DOMAIN_RE.fullmatch(line.strip().lower())
            and (line.strip().lower() == domain or line.strip().lower().endswith("." + domain))
        })
        output = "\n".join(values) if values else (proc.stderr or "Поддомены не найдены.").strip()
        return {"success": proc.returncode == 0, "output": output, "count": len(values), "passive": True}
