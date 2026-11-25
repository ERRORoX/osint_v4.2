"""Native SpiderFoot scan engine for OSINT Panel.

No SpiderFoot web server is started. Each scan is executed by the bundled CLI
inside a managed worker process; results are persisted under data/.
"""
from __future__ import annotations

import atexit
import csv
import io
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPIDERFOOT_ROOT = PROJECT_ROOT / "spiderfoot"
ENTRYPOINT = SPIDERFOOT_ROOT / "sf.py"
DATA_ROOT = PROJECT_ROOT / "data" / "spiderfoot"
SCAN_ROOT = PROJECT_ROOT / "data" / "spiderfoot_scans"
_ALLOWED_PROFILES = {"passive", "footprint", "investigate", "all"}
_ID_RE = re.compile(r"^[a-f0-9]{32}$")
_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}
_PROCESSES: dict[str, subprocess.Popen] = {}
_CATALOG: dict[str, Any] | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _python() -> str:
    """Use the same interpreter/environment as the main OSINT panel."""
    return sys.executable


def _environment() -> dict[str, str]:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    cache = DATA_ROOT / "cache"
    logs = DATA_ROOT / "logs"
    cache.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update({
        "SPIDERFOOT_DATA": str(DATA_ROOT),
        "SPIDERFOOT_CACHE": str(cache),
        "SPIDERFOOT_LOGS": str(logs),
        "PYTHONPATH": str(SPIDERFOOT_ROOT) + os.pathsep + env.get("PYTHONPATH", ""),
        "PYTHONUNBUFFERED": "1",
    })
    return env


def _run_cli(args: list[str], timeout: int = 90) -> subprocess.CompletedProcess:
    if not ENTRYPOINT.is_file():
        raise RuntimeError("Не найден исходный файл spiderfoot/sf.py.")
    return subprocess.run(
        [_python(), str(ENTRYPOINT), *args],
        cwd=str(SPIDERFOOT_ROOT),
        env=_environment(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def _setup_error(detail: str = "") -> dict[str, Any]:
    command = "python -m pip install -r requirements.txt"
    return {
        "success": False,
        "setup_required": True,
        "error": "Не установлены зависимости SpiderFoot в основном окружении OSINT. Установите общий requirements.txt.",
        "detail": detail[-3000:],
        "setup_command": command,
    }


def get_spiderfoot_catalog(force: bool = False) -> dict[str, Any]:
    global _CATALOG
    with _LOCK:
        if _CATALOG is not None and not force:
            return {"success": True, **_CATALOG}
    try:
        modules_result = _run_cli(["-M", "-q"], timeout=120)
        if modules_result.returncode != 0:
            return _setup_error(modules_result.stderr or modules_result.stdout)
        types_result = _run_cli(["-T", "-q"], timeout=120)
        if types_result.returncode != 0:
            return _setup_error(types_result.stderr or types_result.stdout)

        def parse_lines(raw: str) -> list[dict[str, str]]:
            found = []
            for line in raw.splitlines():
                match = re.match(r"^\s*([A-Za-z0-9_]+)\s{2,}(.+?)\s*$", line)
                if match:
                    found.append({"id": match.group(1), "description": match.group(2)})
            return found

        modules = parse_lines(modules_result.stdout)
        event_types = parse_lines(types_result.stdout)
        if not modules:
            return _setup_error("SpiderFoot не вернул список модулей. Проверьте зависимости и журнал.")
        catalog = {
            "version": "4.0.0",
            "modules": modules,
            "event_types": event_types,
            "module_count": len(modules),
            "event_type_count": len(event_types),
        }
        with _LOCK:
            _CATALOG = catalog
        return {"success": True, **catalog}
    except subprocess.TimeoutExpired:
        return _setup_error("Проверка модулей SpiderFoot превысила 120 секунд.")
    except (OSError, RuntimeError) as exc:
        return _setup_error(str(exc))


def _decode_events(raw: str) -> list[dict[str, Any]]:
    """Decode complete JSON event objects, including a still-growing CLI stream."""
    text = (raw or "").lstrip()
    if text.startswith("["):
        text = text[1:]
    decoder = json.JSONDecoder()
    events: list[dict[str, Any]] = []
    while text:
        text = text.lstrip(" \t\r\n,")
        if not text or text.startswith("]"):
            break
        try:
            item, end = decoder.raw_decode(text)
        except json.JSONDecodeError:
            break
        if isinstance(item, dict):
            events.append(item)
        text = text[end:]
    return events


def _normalise_event(event: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": str(event.get("type") or event.get("eventType") or "UNKNOWN"),
        "data": event.get("data", ""),
        "source": str(event.get("source") or ""),
        "module": str(event.get("module") or ""),
        "source_data": event.get("sourceData", ""),
        "generated": event.get("generated"),
        "hash": event.get("hash"),
    }


def _summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    types: dict[str, int] = {}
    modules: dict[str, int] = {}
    for event in events:
        kind = str(event.get("type") or "UNKNOWN")
        types[kind] = types.get(kind, 0) + 1
        module = str(event.get("module") or "Unknown")
        modules[module] = modules.get(module, 0) + 1
    return {
        "events": len(events),
        "unique_types": len(types),
        "unique_modules": len(modules),
        "by_type": dict(sorted(types.items(), key=lambda item: (-item[1], item[0]))),
    }


def _job_file(scan_id: str) -> Path:
    if not _ID_RE.fullmatch(scan_id):
        raise ValueError("Некорректный идентификатор сканирования.")
    return SCAN_ROOT / (scan_id + ".json")


def _persist(job: dict[str, Any], events: list[dict[str, Any]] | None = None) -> None:
    SCAN_ROOT.mkdir(parents=True, exist_ok=True)
    payload = {key: value for key, value in job.items() if key not in {"events", "process"}}
    if events is None:
        events = job.get("events", [])
    payload["events"] = events
    path = _job_file(str(job["id"]))
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _public_job(job: dict[str, Any], events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result = {
        key: value for key, value in job.items()
        if key not in {"events", "process", "stdout_path", "stderr_path", "cancel_requested"}
    }
    if events is not None:
        result["events"] = events
    return result


def _terminate_process(process: subprocess.Popen) -> None:
    try:
        if os.name != "nt":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
        process.wait(timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        try:
            if os.name != "nt":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except OSError:
            pass
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            pass



def _managed_process_ids() -> list[int]:
    """Find only SpiderFoot CLI processes launched from this project's entrypoint."""
    if not Path("/proc").is_dir():
        return []
    expected = str(ENTRYPOINT.resolve())
    found: list[int] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            args = (entry / "cmdline").read_bytes().split(b"\\0")
            decoded = [item.decode("utf-8", errors="replace") for item in args if item]
            if any(os.path.realpath(arg) == expected for arg in decoded[1:]):
                found.append(int(entry.name))
        except (OSError, ProcessLookupError, ValueError):
            continue
    return found


def _terminate_managed_pid(pid: int, grace_seconds: float = 5.0) -> None:
    """Stop a verified project SpiderFoot process without touching unrelated PIDs."""
    if pid <= 1:
        return
    proc_cmdline = Path("/proc") / str(pid) / "cmdline"
    try:
        args = [item.decode("utf-8", errors="replace") for item in proc_cmdline.read_bytes().split(b"\\0") if item]
    except OSError:
        return
    expected = str(ENTRYPOINT.resolve())
    if not any(os.path.realpath(arg) == expected for arg in args[1:]):
        return
    try:
        if os.name != "nt" and os.getpgid(pid) == pid:
            os.killpg(pid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        return
    deadline = time.monotonic() + grace_seconds
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        except PermissionError:
            return
        time.sleep(0.1)
    try:
        if os.name != "nt" and os.getpgid(pid) == pid:
            os.killpg(pid, signal.SIGKILL)
        else:
            os.kill(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass


def _recover_interrupted_scans() -> None:
    """Stop orphaned scans from an earlier panel process and repair their saved states."""
    for pid in _managed_process_ids():
        _terminate_managed_pid(pid)

    if not SCAN_ROOT.is_dir():
        return
    for path in SCAN_ROOT.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("status") not in {"queued", "running", "stopping"}:
                continue
            raw_path = Path(str(payload.get("stdout_path") or ""))
            raw = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.is_file() else ""
            events = [_normalise_event(item) for item in _decode_events(raw)]
            payload.update({
                "status": "failed",
                "finished_at": _now(),
                "pid": None,
                "return_code": -1,
                "error": "Сканирование было прервано при перезапуске OSINT Panel. Сохранённые события оставлены в истории.",
                "events": events,
                "event_count": len(events),
                "summary": _summary(events),
            })
            temporary = path.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(path)
            if raw_path.is_file():
                raw_path.unlink(missing_ok=True)
        except (OSError, json.JSONDecodeError, ValueError):
            continue


def shutdown_spiderfoot() -> None:
    """Stop this panel process's active SpiderFoot jobs during normal shutdown."""
    with _LOCK:
        active = [(scan_id, _PROCESSES.get(scan_id), _JOBS.get(scan_id)) for scan_id in list(_PROCESSES)]
        for _, _, job in active:
            if job:
                job["cancel_requested"] = True
                job["status"] = "stopping"
    for scan_id, process, job in active:
        if process and process.poll() is None:
            _terminate_process(process)
        if not job:
            continue
        with _LOCK:
            raw_path = Path(str(job.get("stdout_path") or ""))
            raw = raw_path.read_text(encoding="utf-8", errors="replace") if raw_path.is_file() else ""
            events = [_normalise_event(item) for item in _decode_events(raw)]
            job.update({
                "status": "cancelled",
                "finished_at": _now(),
                "pid": None,
                "return_code": -1,
                "error": "Сканирование остановлено при завершении OSINT Panel.",
                "events": events,
                "event_count": len(events),
                "summary": _summary(events),
            })
            _persist(job, events)
            _PROCESSES.pop(scan_id, None)



def _worker(scan_id: str) -> None:
    with _LOCK:
        job = _JOBS.get(scan_id)
        if not job:
            return
        if job.get("cancel_requested"):
            job.update({"status": "cancelled", "finished_at": _now(), "error": "Сканирование остановлено пользователем."})
            _persist(job, [])
            return
        job["status"] = "running"
        job["started_at"] = _now()
        job["pid"] = None
        command = [_python(), "-u", str(ENTRYPOINT), "-s", job["target"], "-o", "json", "-q",
                   "-max-threads", str(job["max_threads"])]
        if job["modules"]:
            command.extend(["-m", ",".join(job["modules"])])
        else:
            command.extend(["-u", job["profile"]])
        timeout = job["timeout"]
        stdout_path = Path(job["stdout_path"])
        stderr_path = Path(job["stderr_path"])
        _persist(job, [])

    return_code = -1
    failure = ""
    process = None
    try:
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("w", encoding="utf-8") as stdout_file, stderr_path.open("w", encoding="utf-8") as stderr_file:
            process = subprocess.Popen(
                command,
                cwd=str(SPIDERFOOT_ROOT),
                env=_environment(),
                stdin=subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                close_fds=True,
                start_new_session=(os.name != "nt"),
            )
            with _LOCK:
                _PROCESSES[scan_id] = process
                job = _JOBS[scan_id]
                job["pid"] = process.pid
                _persist(job)
                cancel_requested = bool(job.get("cancel_requested"))
            if cancel_requested:
                _terminate_process(process)
            try:
                return_code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                failure = "Превышено время сканирования. Процесс остановлен по тайм-ауту."
                _terminate_process(process)
                return_code = process.returncode if process.returncode is not None else -1

        raw = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.exists() else ""
        raw_events = _decode_events(raw)
        events = [_normalise_event(item) for item in raw_events]
        stderr = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
        with _LOCK:
            job = _JOBS[scan_id]
            cancelled = bool(job.get("cancel_requested"))
            if cancelled:
                status = "cancelled"
                failure = "Сканирование остановлено пользователем."
            elif failure:
                status = "failed"
            elif return_code == 0:
                status = "completed"
            else:
                status = "failed"
                failure = (stderr or "SpiderFoot завершился с ошибкой.")[-4000:]
            job.update({
                "status": status,
                "finished_at": _now(),
                "return_code": return_code,
                "error": failure,
                "events": events,
                "event_count": len(events),
                "summary": _summary(events),
            })
            _persist(job, events)
            _PROCESSES.pop(scan_id, None)
        try:
            stdout_path.unlink(missing_ok=True)
        except OSError:
            pass
    except Exception as exc:
        with _LOCK:
            job = _JOBS.get(scan_id)
            if job:
                job.update({
                    "status": "failed",
                    "finished_at": _now(),
                    "error": f"{type(exc).__name__}: {exc}",
                    "events": [],
                    "event_count": 0,
                    "summary": _summary([]),
                })
                _persist(job, [])
            _PROCESSES.pop(scan_id, None)


def create_spiderfoot_scan(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Ожидаются параметры сканирования.")
    target = str(payload.get("target") or "").strip()
    if not target:
        raise ValueError("Укажите цель сканирования.")
    if len(target) > 300 or target.startswith("-") or any(ord(char) < 32 for char in target):
        raise ValueError("Цель содержит недопустимые символы или слишком длинная.")
    profile = str(payload.get("profile") or "passive").lower()
    if profile not in _ALLOWED_PROFILES:
        raise ValueError("Неизвестный профиль сканирования.")

    modules = payload.get("modules") or []
    if not isinstance(modules, list):
        raise ValueError("Список модулей должен быть массивом.")
    modules = list(dict.fromkeys(str(item).strip() for item in modules if str(item).strip()))
    if len(modules) > 80:
        raise ValueError("Можно выбрать не более 80 модулей за один запуск.")

    catalog = get_spiderfoot_catalog()
    if not catalog.get("success"):
        raise RuntimeError(catalog.get("error") or "SpiderFoot не готов к работе.")
    available = {item["id"] for item in catalog.get("modules", [])}
    invalid = [item for item in modules if item not in available]
    if invalid:
        raise ValueError("Неизвестные модули SpiderFoot: " + ", ".join(invalid[:10]))

    max_threads = max(1, min(10, int(payload.get("max_threads", 3) or 3)))
    timeout = max(60, min(14400, int(payload.get("timeout", 3600) or 3600)))
    with _LOCK:
        active = sum(1 for item in _JOBS.values() if item.get("status") in {"queued", "running", "stopping"})
        if active >= 2:
            raise RuntimeError("Уже выполняются два сканирования. Дождитесь завершения одного из них.")
        scan_id = uuid.uuid4().hex
        stdout_path = SCAN_ROOT / (scan_id + ".stdout.tmp")
        stderr_path = SCAN_ROOT / (scan_id + ".stderr.log")
        job = {
            "id": scan_id,
            "target": target,
            "profile": profile,
            "modules": modules,
            "max_threads": max_threads,
            "timeout": timeout,
            "status": "queued",
            "created_at": _now(),
            "started_at": None,
            "finished_at": None,
            "pid": None,
            "return_code": None,
            "error": "",
            "event_count": 0,
            "summary": _summary([]),
            "events": [],
            "stdout_path": str(stdout_path),
            "stderr_path": str(stderr_path),
            "cancel_requested": False,
        }
        _JOBS[scan_id] = job
        _persist(job, [])
        threading.Thread(target=_worker, args=(scan_id,), name="spiderfoot-" + scan_id[:8], daemon=True).start()
        return _public_job(job, [])


def get_spiderfoot_scan(scan_id: str, offset: int = 0, limit: int = 250) -> dict[str, Any] | None:
    if not _ID_RE.fullmatch(str(scan_id)):
        return None
    offset = max(0, int(offset))
    limit = max(1, min(500, int(limit)))
    with _LOCK:
        job = _JOBS.get(scan_id)
        if job:
            events = list(job.get("events") or [])
            if job.get("status") in {"queued", "running", "stopping"}:
                path = Path(job["stdout_path"])
                try:
                    events = [_normalise_event(item) for item in _decode_events(path.read_text(encoding="utf-8", errors="replace"))] if path.is_file() else events
                except OSError:
                    pass
            public = _public_job(job, events[offset:offset + limit])
            public["event_count"] = len(events)
            public["summary"] = _summary(events) if job.get("status") in {"queued", "running", "stopping"} else job.get("summary", _summary(events))
            public["offset"] = offset
            public["limit"] = limit
            return public
    path = _job_file(scan_id)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    events = payload.pop("events", [])
    payload["events"] = events[offset:offset + limit]
    payload["offset"] = offset
    payload["limit"] = limit
    return payload


def list_spiderfoot_scans(limit: int = 50) -> list[dict[str, Any]]:
    limit = max(1, min(200, int(limit)))
    with _LOCK:
        active = [_public_job(job) for job in _JOBS.values()]
    seen = {item["id"] for item in active}
    persisted = []
    SCAN_ROOT.mkdir(parents=True, exist_ok=True)
    for path in sorted(SCAN_ROOT.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("id") not in seen:
                payload.pop("events", None)
                persisted.append(payload)
        except (OSError, json.JSONDecodeError):
            continue
        if len(persisted) >= limit:
            break
    combined = active + persisted
    combined.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return combined[:limit]


def stop_spiderfoot_scan(scan_id: str) -> dict[str, Any]:
    if not _ID_RE.fullmatch(str(scan_id)):
        raise ValueError("Некорректный идентификатор сканирования.")
    with _LOCK:
        job = _JOBS.get(scan_id)
        process = _PROCESSES.get(scan_id)
        if not job or job.get("status") not in {"queued", "running", "stopping"}:
            raise ValueError("Активное сканирование не найдено.")
        job["cancel_requested"] = True
        job["status"] = "stopping"
    if process:
        _terminate_process(process)
    return {"success": True, "id": scan_id, "status": "stopping"}


def export_spiderfoot_scan(scan_id: str, export_format: str = "json") -> tuple[bytes, str, str]:
    scan = get_spiderfoot_scan(scan_id, offset=0, limit=500)
    if not scan:
        raise ValueError("Сканирование не найдено.")
    if scan.get("status") in {"queued", "running", "stopping"}:
        raise ValueError("Нельзя экспортировать незавершённое сканирование.")
    path = _job_file(scan_id)
    payload = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else scan
    events = payload.get("events", [])
    if export_format == "json":
        content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        return content, "application/json; charset=utf-8", f"spiderfoot-{scan_id}.json"
    if export_format == "csv":
        stream = io.StringIO()
        fields = ["type", "data", "source", "module", "source_data", "generated"]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(events)
        return stream.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8", f"spiderfoot-{scan_id}.csv"
    raise ValueError("Формат экспорта должен быть json или csv.")


def run_spiderfoot_sync(payload: dict[str, Any]) -> dict[str, Any]:
    job = create_spiderfoot_scan(payload)
    deadline = time.monotonic() + max(120, int(payload.get("timeout", 3600) or 3600) + 30)
    while time.monotonic() < deadline:
        current = get_spiderfoot_scan(job["id"], offset=0, limit=500)
        if current and current.get("status") in {"completed", "failed", "cancelled"}:
            return {
                "success": current["status"] == "completed",
                "scan_id": job["id"],
                "status": current["status"],
                "events": current.get("events", []),
                "output": json.dumps(current.get("events", []), ensure_ascii=False),
                "error": current.get("error") or "",
                "summary": current.get("summary", {}),
            }
        time.sleep(1)
    stop_spiderfoot_scan(job["id"])
    return {"success": False, "scan_id": job["id"], "error": "Превышено время ожидания результата."}

# Repair orphaned jobs on every panel start. Normal shutdown is handled via atexit;
# startup recovery also covers SIGKILL and crashes where atexit cannot run.
_recover_interrupted_scans()
atexit.register(shutdown_spiderfoot)
