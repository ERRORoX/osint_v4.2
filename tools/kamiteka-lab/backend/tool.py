"""Safe, allow-listed local tasks for the KAMITEKA OSINT workspace."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tools.base import ToolBase


class ToolKamitekaLab(ToolBase):
    @property
    def tool_id(self) -> str:
        return "kamiteka-lab"

    @property
    def name(self) -> str:
        return "KAMITEKA OSINT — лаборатория"

    @property
    def description(self) -> str:
        return "Запуск заранее определённых локальных OSINT-заданий кнопками."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        action = str((params or {}).get("action") or "").strip()
        if action == "check_and_prepare":
            return self._check_and_prepare()
        if action == "amass_passive":
            return self._amass_passive()
        return {
            "success": False,
            "error": "Неизвестное задание. Разрешены только зарегистрированные действия.",
            "output": "Неизвестное задание. Произвольное выполнение команд отключено.",
        }

    @staticmethod
    def _workspace() -> Path:
        return Path.home() / "kamiteka_osint"

    def _check_and_prepare(self) -> dict[str, Any]:
        root = self._workspace()
        subdirs = ("domains", "documents", "reports")
        for name in subdirs:
            (root / name).mkdir(parents=True, exist_ok=True)

        binaries = (
            "amass", "theHarvester", "spiderfoot", "sf.py", "exiftool",
            "pdfinfo", "pdftotext", "curl", "wget", "whois", "dig", "jq",
        )
        lines = [
            "ПРОВЕРКА ЛОКАЛЬНОЙ СИСТЕМЫ",
            f"ОС: {platform.platform()}",
            f"Python: {platform.python_version()}",
            f"Рабочая папка: {root}",
            "",
            "ДОСТУПНОСТЬ ИНСТРУМЕНТОВ:",
        ]
        for binary in binaries:
            found = shutil.which(binary)
            lines.append(f"[{'OK' if found else 'НЕТ'}] {binary}" + (f" — {found}" if found else ""))

        try:
            usage = shutil.disk_usage(root)
            lines.extend([
                "",
                "ХРАНИЛИЩЕ:",
                f"Всего: {usage.total // (1024 ** 3)} GiB",
                f"Свободно: {usage.free // (1024 ** 3)} GiB",
            ])
        except OSError as exc:
            lines.extend(["", f"Не удалось проверить диск: {exc}"])

        lines.extend(["", "ПАПКИ РАБОЧЕГО ПРОСТРАНСТВА:"])
        for name in subdirs:
            lines.append(f"[OK] {root / name}")

        output = "\n".join(lines)
        report = root / "reports" / "system_check.txt"
        report.write_text(
            output + "\n\nПроверено: " + datetime.now(timezone.utc).isoformat(),
            encoding="utf-8",
        )
        return {
            "success": True,
            "action": "check_and_prepare",
            "output": output,
            "report_path": str(report),
            "workspace": str(root),
        }

    def _amass_passive(self) -> dict[str, Any]:
        binary = shutil.which("amass")
        if not binary:
            message = "Amass не установлен или не найден в PATH. Сначала выполни проверку Kali."
            return {"success": False, "error": message, "output": message}

        root = self._workspace()
        domains_dir = root / "domains"
        reports_dir = root / "reports"
        domains_dir.mkdir(parents=True, exist_ok=True)
        reports_dir.mkdir(parents=True, exist_ok=True)
        output_file = domains_dir / "kamiteka.eu_subdomains.txt"
        log_file = reports_dir / "amass_passive.log"

        command = [binary, "enum", "-passive", "-d", "kamiteka.eu", "-o", str(output_file)]
        try:
            completed = subprocess.run(
                command,
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            log_file.write_text(
                str(stdout) + "\n" + str(stderr) + "\nПревышено время ожидания (300 секунд).",
                encoding="utf-8",
            )
            return {
                "success": False,
                "error": "Amass превысил лимит времени 300 секунд.",
                "output": "Пассивный сбор остановлен по тайм-ауту. Частичный журнал сохранён: " + str(log_file),
                "report_path": str(log_file),
            }
        except OSError as exc:
            return {"success": False, "error": str(exc), "output": str(exc)}

        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        log_file.write_text(
            "КОМАНДА: amass enum -passive -d kamiteka.eu\n\n"
            + stdout + "\n" + stderr,
            encoding="utf-8",
        )
        found = []
        if output_file.is_file():
            found = sorted({
                line.strip().lower()
                for line in output_file.read_text(encoding="utf-8", errors="replace").splitlines()
                if line.strip()
            })
        summary = [
            "ПАССИВНЫЙ ПОИСК ПОДДОМЕНОВ KAMITEKA",
            f"Код завершения: {completed.returncode}",
            f"Уникальных имён найдено: {len(found)}",
            f"Файл результатов: {output_file}",
            f"Журнал: {log_file}",
            "",
            stdout.strip(),
            stderr.strip(),
        ]
        if found:
            summary.extend(["", "НАЙДЕННЫЕ ИМЕНА:"] + found[:300])
        return {
            "success": completed.returncode == 0,
            "action": "amass_passive",
            "output": "\n".join(part for part in summary if part is not None),
            "result_count": len(found),
            "result_path": str(output_file),
            "report_path": str(log_file),
            "error": None if completed.returncode == 0 else f"Amass завершился с кодом {completed.returncode}.",
        }
