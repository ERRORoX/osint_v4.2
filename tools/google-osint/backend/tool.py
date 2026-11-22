"""
Объединённый инструмент проверки собственного или разрешённого email.
Запускает Holehe и h8mail только после явного подтверждения полномочий.
"""
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
import importlib.util
from pathlib import Path

import requests

from tools.base import ToolBase

_EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")


def _load_helper_class(filename: str, class_name: str, module_name: str):
    helper_path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, helper_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load Google OSINT helper: {filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    helper_class = getattr(module, class_name, None)
    if not isinstance(helper_class, type):
        raise TypeError(f"Missing helper class {class_name} in {filename}")
    return helper_class


class ToolGoogleOsint(ToolBase):
    @property
    def tool_id(self) -> str:
        return "google-osint"

    @property
    def name(self) -> str:
        return "Google OSINT"

    @property
    def description(self) -> str:
        return "Проверка собственного или разрешённого email через подключённые публичные сервисы."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        email = (params.get("email") or "").strip()
        run_holehe = bool(params.get("run_holehe", True))
        run_h8mail = bool(params.get("run_h8mail", True))
        run_emailrep = bool(params.get("run_emailrep", True))

        if not _EMAIL_RE.fullmatch(email):
            return {"success": False, "error": "Укажите корректный email-адрес."}
        if params.get("authorized") is not True:
            return {
                "success": False,
                "error": "Подтвердите, что это ваш адрес или у вас есть разрешение на проверку.",
            }
        if not run_holehe and not run_h8mail and not run_emailrep:
            return {"success": False, "error": "Включите хотя бы один источник проверки."}

        ToolHolehe = _load_helper_class("holehe.py", "ToolHolehe", "_osint_google_holehe")
        ToolH8mail = _load_helper_class("h8mail.py", "ToolH8mail", "_osint_google_h8mail")

        hunter_key = (os.environ.get("TH_HUNTER_KEY") or os.environ.get("H8MAIL_HUNTER_KEY") or "").strip()
        hibp_key = (os.environ.get("H8MAIL_HIBP") or "").strip()
        keys_present = bool(hunter_key or hibp_key)

        results: dict[str, dict[str, Any]] = {
            "holehe": {"success": False, "status": "skipped", "output": "Проверка отключена.", "stats": {"duration_ms": 0}},
            "h8mail": {"success": False, "status": "skipped", "output": "Проверка отключена.", "stats": {"duration_ms": 0}, "keys_present": keys_present},
            "emailrep": {"success": False, "status": "skipped", "output": "Проверка отключена.", "stats": {"duration_ms": 0}},
        }

        def run_one(kind: str):
            started = time.perf_counter()
            try:
                if kind == "holehe":
                    result = ToolHolehe().run({"email": email, "only_used": True})
                elif kind == "h8mail":
                    result = ToolH8mail().run({"email": email, "skip_defaults": False})
                else:
                    response = requests.get(
                        "https://emailrep.io/" + requests.utils.quote(email, safe=""),
                        headers={"User-Agent": "OSINT-Panel-Email-Intelligence/1.0", "Accept": "application/json"},
                        timeout=12,
                    )
                    if response.status_code == 429:
                        retry_after = response.headers.get("Retry-After")
                        wait_hint = f" Повторите не раньше чем через {retry_after} сек." if retry_after and retry_after.isdigit() else " Повторите позже; автоматические повторы отключены, чтобы не усиливать ограничение."
                        return kind, {
                            "success": False,
                            "status": "rate_limited",
                            "output": "EmailRep временно ограничил частоту запросов (HTTP 429)." + wait_hint,
                            "stats": {"duration_ms": int((time.perf_counter() - started) * 1000), "http_status": 429},
                        }
                    response.raise_for_status()
                    payload = response.json()
                    if not isinstance(payload, dict) or payload.get("error"):
                        raise RuntimeError(str(payload.get("error") or "EmailRep вернул некорректный ответ"))
                    details = payload.get("details") if isinstance(payload.get("details"), dict) else {}
                    safe_data = {
                        "reputation": payload.get("reputation"),
                        "suspicious": payload.get("suspicious"),
                        "references": payload.get("references"),
                        "blacklisted": details.get("blacklisted"),
                        "malicious_activity": details.get("malicious_activity"),
                        "credentials_leaked": details.get("credentials_leaked"),
                        "data_breach": details.get("data_breach"),
                        "domain_exists": details.get("domain_exists"),
                        "domain_reputation": details.get("domain_reputation"),
                        "disposable": details.get("disposable"),
                        "spam": details.get("spam"),
                        "free_provider": details.get("free_provider"),
                    }
                    result = {"success": True, "output": __import__("json").dumps(safe_data, ensure_ascii=False, indent=2)}
                ok = bool(result.get("success"))
                output = (result.get("output") or result.get("error") or "").strip()
                partial_source = kind == "holehe" and "csrf token" in output.lower()
                payload = {
                    "success": ok,
                    "status": "partial" if ok and partial_source else ("completed" if ok else "error"),
                    "output": output or ("Проверка завершена без текстового вывода." if ok else "Источник вернул ошибку без подробностей."),
                    "warning": "Holehe сообщил об ошибке получения CSRF-токена у одного из сайтов; остальные строки не следует считать полной проверкой." if partial_source else None,
                    "stats": {
                        "duration_ms": int((time.perf_counter() - started) * 1000),
                        "returncode": result.get("returncode"),
                    },
                }
                if kind == "h8mail":
                    payload["keys_present"] = keys_present
                return kind, payload
            except Exception as exc:
                payload = {
                    "success": False,
                    "status": "error",
                    "output": f"{type(exc).__name__}: {exc}",
                    "stats": {"duration_ms": int((time.perf_counter() - started) * 1000)},
                }
                if kind == "h8mail":
                    payload["keys_present"] = keys_present
                return kind, payload

        jobs = [name for name, enabled in (("holehe", run_holehe), ("h8mail", run_h8mail), ("emailrep", run_emailrep)) if enabled]
        with ThreadPoolExecutor(max_workers=min(3, len(jobs))) as pool:
            futures = [pool.submit(run_one, name) for name in jobs]
            for future in as_completed(futures):
                name, payload = future.result()
                results[name] = payload

        completed = [r for r in results.values() if r.get("status") in {"completed", "partial"}]
        errors = [r for r in results.values() if r.get("status") == "error"]
        limited = [r for r in results.values() if r.get("status") == "rate_limited"]
        partial_sources = [r for r in results.values() if r.get("status") == "partial"]
        return {
            "success": bool(completed),
            "partial": bool((completed and (errors or limited)) or limited),
            "email": email,
            "results": results,
            "summary": {
                "completed": len(completed),
                "errors": len(errors),
                "rate_limited": len(limited),
                "partial": len(partial_sources),
                "skipped": sum(1 for r in results.values() if r.get("status") == "skipped"),
            },
        }
