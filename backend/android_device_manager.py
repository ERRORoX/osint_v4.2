"""Local Android device management for the OSINT Panel People Database."""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from flask import jsonify, request

from db.database import get_db
from db.people_store import create_person, update_person
from db.graph_store import list_investigations

ROOT = Path(__file__).resolve().parent.parent
COMPANION = ROOT / "БАЗА ЛЮДЕЙ" / "android-companion"
APK = COMPANION / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"
PACKAGE = "ru.errorox.contacts"
ACTION = "ru.errorox.contacts.SYNC"
WATCH_CONFIG = ROOT / "data" / "android_device_settings.json"

_LOCK = threading.RLock()
_WATCH_ENABLED = False
_WATCH_THREAD = None
_LAST_SYNC = {}
_LAST_ERROR = {}
_IMPORTED = {}
_DEVICE_SYNC_LOCK = threading.Lock()


def _local_only():
    return request.remote_addr in {"127.0.0.1", "::1"}


def _format_command_error(result, limit=2400):
    parts = []
    if result.stdout and result.stdout.strip():
        parts.append("STDOUT:\\n" + result.stdout.strip())
    if result.stderr and result.stderr.strip():
        parts.append("STDERR:\\n" + result.stderr.strip())
    message = "\\n".join(parts) or "Команда завершилась с ошибкой без текста."
    if len(message) <= limit:
        return message
    half = (limit - 40) // 2
    return message[:half] + "\\n… середина сообщения сокращена …\\n" + message[-half:]


def _run(args, timeout=20, cwd=ROOT):
    try:
        result = subprocess.run(
            args, cwd=str(cwd), capture_output=True, text=True,
            timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        error = exc.stderr or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        if isinstance(error, bytes):
            error = error.decode(errors="replace")
        raise RuntimeError(
            f"Превышено время ожидания ({timeout} сек.) для команды "
            f"{args[0]}.\\n{output}\\n{error}".strip()
        ) from exc
    except OSError as exc:
        raise RuntimeError(f"Не удалось запустить {args[0]}: {exc}") from exc
    if result.returncode:
        raise RuntimeError(
            f"Код завершения: {result.returncode}\\n"
            + _format_command_error(result)
        )
    return result.stdout.strip()


def _adb():
    from shutil import which
    if not which("adb"):
        raise RuntimeError("ADB не найден. Для работы USB-устройств необходим Android Platform Tools (adb).")
    return "adb"


def _devices():
    adb = _adb()
    output = _run([adb, "devices", "-l"])
    items = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 2 or parts[1] != "device":
            continue
        serial = parts[0]
        props = {}
        for item in parts[2:]:
            if ":" in item:
                key, value = item.split(":", 1)
                props[key] = value
        def device_property(name, fallback=""):
            try:
                return _run([adb, "-s", serial, "shell", "getprop", name], 8) or fallback
            except Exception:
                return fallback

        model = device_property("ro.product.model", props.get("model", "Android"))
        manufacturer = device_property("ro.product.manufacturer")
        android = device_property("ro.build.version.release")
        try:
            installed = bool(_run([adb, "-s", serial, "shell", "pm", "path", PACKAGE], 8))
        except Exception:
            installed = False
        with _LOCK:
            last_sync = _LAST_SYNC.get(serial, "")
            last_error = _LAST_ERROR.get(serial, "")
            imported = _IMPORTED.get(serial, 0)
        items.append({
            "serial": serial, "model": model or props.get("model", "Android"),
            "manufacturer": manufacturer, "android": android,
            "state": "connected", "app_installed": installed,
            "last_sync": last_sync, "last_error": last_error,
            "imported": imported,
        })
    return items


def _build_apk():
    if APK.is_file():
        source_files = (
            list(COMPANION.rglob("*.kt"))
            + list(COMPANION.rglob("*.xml"))
            + list(COMPANION.rglob("*.gradle"))
            + list(COMPANION.rglob("*.properties"))
        )
        if source_files and APK.stat().st_mtime >= max(p.stat().st_mtime for p in source_files):
            return APK
    from shutil import which
    gradle = which("gradle")
    if not gradle:
        raise RuntimeError("Не найден Gradle 8.9+. Необходимо установить Gradle 8.9 или новее.")
    try:
        version = _run([gradle, "--version"], 20)
    except Exception as exc:
        from shutil import which as find_executable
        java = find_executable("java")
        java_info = "Java: не найдена в PATH."
        if java:
            try:
                java_info = "Java (" + java + "):\\n" + _run([java, "-version"], 10)
            except Exception as java_exc:
                java_info = "Java (" + java + ") также завершилась с ошибкой: " + str(java_exc)
        raise RuntimeError(
            "Не удалось запустить проверку Gradle.\\n"
            f"Путь Gradle: {gradle}\\n{java_info}\\n"
            f"Подробности Gradle: {exc}"
        ) from exc
    match = re.search(r"Gradle\s+(\d+\.\d+)", version)
    if not match or tuple(map(int, match.group(1).split("."))) < (8, 9):
        raise RuntimeError("Для сборки Android-компаньона требуется Gradle 8.9 или новее.")
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not sdk:
        default_sdk = Path.home() / "Android" / "Sdk"
        if default_sdk.is_dir():
            sdk = str(default_sdk)
            os.environ["ANDROID_HOME"] = sdk
            os.environ["ANDROID_SDK_ROOT"] = sdk
    if not sdk:
        raise RuntimeError("Не найден Android SDK. Требуется Android SDK Platform 35.")
    _run([gradle, "assembleDebug"], timeout=300, cwd=COMPANION)
    if not APK.is_file():
        raise RuntimeError("Gradle завершил сборку, но debug APK не найден.")
    return APK


def _unescape_vcard(value):
    return (value.replace("\\n", " ").replace("\\N", " ")
            .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


def _parse_vcf(raw):
    cards = re.findall(r"BEGIN:VCARD[\s\S]*?END:VCARD", raw, flags=re.I)
    parsed = []
    for card in cards:
        card = re.sub(r"\r?\n[ \t]", "", card)
        item = {"phones": [], "emails": [], "name": "", "notes": ""}
        for line in card.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.split(";", 1)[0].upper()
            value = _unescape_vcard(value.strip())
            if key == "FN":
                item["name"] = value
            elif key == "N" and not item["name"]:
                item["name"] = " ".join(reversed([p for p in value.split(";") if p]))
            elif key == "TEL" and value:
                item["phones"].append(value)
            elif key == "EMAIL" and value:
                item["emails"].append(value)
            elif key in ("NOTE", "ORG") and value:
                item["notes"] = (item["notes"] + " " + value).strip()
        item["phones"] = list(dict.fromkeys(item["phones"]))
        item["emails"] = list(dict.fromkeys(item["emails"]))
        if item["name"] or item["phones"] or item["emails"]:
            parsed.append(item)
    return parsed


def _import_vcf(serial, raw):
    active_id = list_investigations().get("active_id")
    contacts = _parse_vcf(raw)
    imported = skipped = updated = 0
    for item in contacts:
        phones = item["phones"]
        emails = item["emails"]
        if not phones:
            skipped += 1
            continue
        phone = phones[0][:80]
        normalized = re.sub(r"[^0-9+]", "", phone)
        with get_db() as conn:
            row = conn.execute(
                """SELECT p.id, p.full_name, p.email FROM people p
                   LEFT JOIN person_identifiers i ON i.person_id=p.id
                   WHERE p.investigation_id IS ? AND
                   (replace(replace(replace(p.phone,' ',''),'-',''),'(', '') LIKE ?
                    OR (i.kind='phone' AND i.normalized_value=?))
                   ORDER BY p.id LIMIT 1""",
                (active_id, "%" + normalized[-10:], normalized),
            ).fetchone()
        if row:
            person_id = row["id"]
            if emails and not row["email"]:
                update_person(person_id, {"email": emails[0]}, active_id)
            updated += 1
        else:
            name = (item["name"] or phone)[:180]
            person_id = create_person({
                "full_name": name, "phone": phone,
                "email": emails[0] if emails else "",
                "notes": item["notes"],
                "identifiers": ([{"kind": "phone", "value": p} for p in phones]
                                + [{"kind": "email", "value": e} for e in emails]),
                "source_note": "Импорт контактов с Android-устройства " + serial,
                "confidence": "unverified",
            }, active_id)
            imported += 1
        with get_db() as conn:
            for extra in phones[1:]:
                value = re.sub(r"[^0-9+]", "", extra)
                if value:
                    conn.execute(
                        """INSERT OR IGNORE INTO person_identifiers
                           (person_id,kind,value,normalized_value,confidence)
                           VALUES (?,'phone',?,?,'unverified')""",
                        (person_id, extra[:500], value),
                    )
            for email in emails:
                value = email.casefold()
                conn.execute(
                    """INSERT OR IGNORE INTO person_identifiers
                       (person_id,kind,value,normalized_value,confidence)
                       VALUES (?,'email',?,?,'unverified')""",
                    (person_id, email[:500], value),
                )
    return {"total": len(contacts), "imported": imported, "updated": updated, "skipped_without_phone": skipped}


def _sync_one_unlocked(serial):
    adb = _adb()
    apk = _build_apk()
    _run([adb, "-s", serial, "install", "-r", str(apk)], timeout=90)
    _run([adb, "-s", serial, "shell", "am", "start", "-n", PACKAGE + "/.MainActivity"], 20)
    time.sleep(1)
    _run([adb, "-s", serial, "shell", "run-as", PACKAGE, "rm", "-f", "files/contacts.vcf"], 10)
    _run([adb, "-s", serial, "shell", "am", "broadcast", "-a", ACTION, "-n", PACKAGE + "/.SyncReceiver"], 20)
    deadline = time.time() + 60
    raw = ""
    while time.time() < deadline:
        try:
            raw = subprocess.run(
                [adb, "-s", serial, "exec-out", "run-as", PACKAGE, "cat", "files/contacts.vcf"],
                capture_output=True, timeout=12, check=False,
            ).stdout.decode("utf-8", errors="replace")
            if raw.strip():
                break
        except Exception:
            pass
        time.sleep(2)
    if not raw.strip():
        raise RuntimeError("Контакты не экспортированы. Разблокируйте телефон и разрешите приложению доступ к контактам.")
    result = _import_vcf(serial, raw)
    with _LOCK:
        _LAST_SYNC[serial] = time.strftime("%Y-%m-%d %H:%M:%S")
        _LAST_ERROR.pop(serial, None)
        _IMPORTED[serial] = result["imported"] + result["updated"]
    return result


def _sync_one(serial):
    with _DEVICE_SYNC_LOCK:
        return _sync_one_unlocked(serial)


def _watch_loop():
    seen = set()
    while True:
        with _LOCK:
            enabled = _WATCH_ENABLED
        if not enabled:
            time.sleep(1)
            continue
        try:
            current = _devices()
            connected = {item["serial"] for item in current}
            seen.intersection_update(connected)
            for item in current:
                serial = item["serial"]
                if serial in seen:
                    continue
                seen.add(serial)
                try:
                    _sync_one(serial)
                except Exception as exc:
                    with _LOCK:
                        _LAST_ERROR[serial] = str(exc)[:500]
                    seen.discard(serial)
                    time.sleep(2)
        except Exception:
            pass
        time.sleep(4)


def register_android_device_routes(app):
    global _WATCH_THREAD, _WATCH_ENABLED
    try:
        saved = json.loads(WATCH_CONFIG.read_text(encoding="utf-8"))
        _WATCH_ENABLED = bool(saved.get("enabled"))
    except (OSError, ValueError, TypeError):
        _WATCH_ENABLED = False
    if _WATCH_ENABLED and (_WATCH_THREAD is None or not _WATCH_THREAD.is_alive()):
        _WATCH_THREAD = threading.Thread(target=_watch_loop, name="android-device-watcher", daemon=True)
        _WATCH_THREAD.start()

    @app.get("/api/android/devices")
    def android_devices_list():
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        try:
            return jsonify({"success": True, "devices": _devices(), "watching": _WATCH_ENABLED})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc), "devices": [], "watching": _WATCH_ENABLED}), 503

    @app.post("/api/android/devices/<path:serial>/sync")
    def android_device_sync(serial):
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", serial):
            return jsonify({"success": False, "error": "Некорректный идентификатор устройства."}), 400
        try:
            if serial not in {d["serial"] for d in _devices()}:
                return jsonify({"success": False, "error": "Устройство не подключено или не подтверждено на телефоне."}), 404
            result = _sync_one(serial)
            return jsonify({"success": True, "result": result})
        except Exception as exc:
            with _LOCK:
                _LAST_ERROR[serial] = str(exc)[:500]
            return jsonify({"success": False, "error": str(exc)}), 503

    @app.post("/api/android/watch")
    def android_watch_toggle():
        global _WATCH_ENABLED, _WATCH_THREAD
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        payload = request.get_json(silent=True) or {}
        with _LOCK:
            _WATCH_ENABLED = bool(payload.get("enabled"))
            WATCH_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            temp_path = WATCH_CONFIG.with_suffix(".tmp")
            temp_path.write_text(json.dumps({"enabled": _WATCH_ENABLED}), encoding="utf-8")
            temp_path.replace(WATCH_CONFIG)
            if _WATCH_THREAD is None or not _WATCH_THREAD.is_alive():
                _WATCH_THREAD = threading.Thread(target=_watch_loop, name="android-device-watcher", daemon=True)
                _WATCH_THREAD.start()
            enabled = _WATCH_ENABLED
        return jsonify({"success": True, "watching": enabled})
