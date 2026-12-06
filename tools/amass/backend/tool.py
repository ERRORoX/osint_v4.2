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
        timed_out = False
        return_code = None
        stdout = ""
        stderr = ""
        try:
            # Amass timeout is measured in minutes. Keep the process deadline
            # slightly longer so it can flush results before the wrapper stops it.
            proc = subprocess.run(
                [binary, "enum", "-passive", "-d", domain, "-timeout", "8"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=540,
                check=False,
            )
            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
            return_code = proc.returncode
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
        except OSError as exc:
            return {"success": False, "error": f"Не удалось запустить Amass: {type(exc).__name__}"}

        # Amass normally emits one hostname per line. Also extract hostnames
        # from diagnostic lines, while strictly limiting results to this domain.
        candidates = set()
        for line in stdout.splitlines():
            for token in re.findall(r"(?i)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}", line):
                value = token.rstrip(".").lower()
                if _DOMAIN_RE.fullmatch(value) and (value == domain or value.endswith("." + domain)):
                    candidates.add(value)
        values = sorted(candidates)
        output_lines = list(values)
        warning = "Amass достиг лимита времени; сохранены частичные результаты." if timed_out else ""
        if stderr.strip():
            output_lines.append("[Диагностика Amass] " + stderr.strip()[:3000])
        if warning:
            output_lines.append("[Предупреждение] " + warning)
        if not values and not timed_out and stderr.strip():
            output_lines.append("Поддомены не найдены.")
        output = "\\n".join(output_lines) if output_lines else "Поддомены не найдены."
        # A non-zero exit or timeout must not discard valid domains already found.
        return {
            "success": bool(values) or (return_code == 0 and not timed_out),
            "output": output,
            "count": len(values),
            "partial": timed_out,
            "warning": warning or None,
            "return_code": return_code,
            "passive": True,
        }
