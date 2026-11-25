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

        if not _EMAIL_RE.fullmatch(email):
            return {"success": False, "error": "Укажите корректный email-адрес."}
        if params.get("authorized") is not True:
            return {
                "success": False,
                "error": "Подтвердите, что это ваш адрес или у вас есть разрешение на проверку.",
            }
        if not run_holehe and not run_h8mail:
            return {"success": False, "error": "Включите хотя бы один источник проверки."}

        ToolHolehe = _load_helper_class("holehe.py", "ToolHolehe", "_osint_google_holehe")
        ToolH8mail = _load_helper_class("h8mail.py", "ToolH8mail", "_osint_google_h8mail")

        hunter_key = (os.environ.get("TH_HUNTER_KEY") or os.environ.get("H8MAIL_HUNTER_KEY") or "").strip()
        hibp_key = (os.environ.get("H8MAIL_HIBP") or "").strip()
        keys_present = bool(hunter_key or hibp_key)

        results: dict[str, dict[str, Any]] = {
            "holehe": {"success": False, "status": "skipped", "output": "Проверка отключена.", "stats": {"duration_ms": 0}},
            "h8mail": {"success": False, "status": "skipped", "output": "Проверка отключена.", "stats": {"duration_ms": 0}, "keys_present": keys_present},
        }

        def run_one(kind: str):
            started = time.perf_counter()
            try:
                if kind == "holehe":
                    result = ToolHolehe().run({"email": email, "only_used": True})
                else:
                    result = ToolH8mail().run({"email": email, "skip_defaults": False})
                ok = bool(result.get("success"))
                output = (result.get("output") or result.get("error") or "").strip()
                payload = {
                    "success": ok,
                    "status": "completed" if ok else "error",
                    "output": output or ("Проверка завершена без текстового вывода." if ok else "Источник вернул ошибку без подробностей."),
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

        jobs = [name for name, enabled in (("holehe", run_holehe), ("h8mail", run_h8mail)) if enabled]
        with ThreadPoolExecutor(max_workers=min(2, len(jobs))) as pool:
            futures = [pool.submit(run_one, name) for name in jobs]
            for future in as_completed(futures):
                name, payload = future.result()
                results[name] = payload

        completed = [r for r in results.values() if r.get("status") == "completed"]
        errors = [r for r in results.values() if r.get("status") == "error"]
        return {
            "success": bool(completed),
            "partial": bool(completed and errors),
            "email": email,
            "results": results,
            "summary": {
                "completed": len(completed),
                "errors": len(errors),
                "skipped": sum(1 for r in results.values() if r.get("status") == "skipped"),
            },
        }
