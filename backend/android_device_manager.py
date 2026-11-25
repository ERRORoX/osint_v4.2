"""Local Android device management for the OSINT Panel People Database."""
from __future__ import annotations

import json
import base64
import logging
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from flask import jsonify, request

from db.database import get_db
from db.attachment_store import save_attachment_bytes
from db.people_store import create_person, update_person, delete_person
from db.graph_store import list_investigations

logger = logging.getLogger(__name__)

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
        parts.append("STDOUT:\n" + result.stdout.strip())
    if result.stderr and result.stderr.strip():
        parts.append("STDERR:\n" + result.stderr.strip())
    message = "\n".join(parts) or "Команда завершилась с ошибкой без текста."
    if len(message) <= limit:
        return message
    half = (limit - 40) // 2
    return message[:half] + "\n… середина сообщения сокращена …\n" + message[-half:]


def _run(args, timeout=20, cwd=ROOT, env=None):
    try:
        result = subprocess.run(
            args, cwd=str(cwd), capture_output=True, text=True,
            timeout=timeout, check=False, env=env,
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
            f"{args[0]}.\n{output}\n{error}".strip()
        ) from exc
    except OSError as exc:
        raise RuntimeError(f"Не удалось запустить {args[0]}: {exc}") from exc
    if result.returncode:
        raise RuntimeError(
            f"Код завершения: {result.returncode}\n"
            + _format_command_error(result)
        )
    return result.stdout.strip()


def _adb():
    from shutil import which
    if not which("adb"):
        raise RuntimeError("ADB не найден. Для работы USB-устройств необходим Android Platform Tools (adb).")
    return "adb"


def _devices():
    """List every ADB transport state; only query Android properties for authorized devices."""
    adb = _adb()
    output = _run([adb, "devices", "-l"])
    items = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 2 or parts[0].startswith("*"):
            continue
        serial, adb_state = parts[0].strip(), parts[1].strip()
        if not serial:
            continue
        props = {}
        for item in parts[2:]:
            if ":" in item:
                key, value = item.split(":", 1)
                props[key] = value
        model = props.get("model", "Android")
        manufacturer = ""
        android = ""
        if adb_state == "device":
            def device_property(name, fallback=""):
                try:
                    return _run([adb, "-s", serial, "shell", "getprop", name], 8) or fallback
                except Exception:
                    return fallback
            model = device_property("ro.product.model", model)
            manufacturer = device_property("ro.product.manufacturer")
            android = device_property("ro.build.version.release")

        # Convert known Xiaomi/Redmi hardware identifiers into readable
        # commercial names. Keep unknown model strings untouched.
        model_code = str(model or "").strip().upper()
        known_models = {
            "24116RACCG": "Redmi Note 14 Pro 4G",
        }
        display_name = known_models.get(model_code) or " ".join(
            part for part in (manufacturer, model) if str(part or "").strip()
        ) or "Android"
        with _LOCK:
            last_sync = _LAST_SYNC.get(serial, "")
            last_error = _LAST_ERROR.get(serial, "")
            imported = _IMPORTED.get(serial, 0)
        items.append({
            "serial": serial, "model": model or "Android",
            "manufacturer": manufacturer, "display_name": display_name,
            "android": android,
            "state": adb_state, "app_installed": False,
            "last_sync": last_sync, "last_error": last_error,
            "imported": imported,
        })
    return items


def _managed_gradle():
    """Use an isolated, checksum-verified Gradle distribution instead of system Gradle."""
    import hashlib
    import urllib.request
    import zipfile

    version = "8.9"
    cache_root = Path.home() / ".cache" / "errorox" / "gradle"
    install_dir = cache_root / f"gradle-{version}"
    executable = install_dir / "bin" / "gradle"
    if executable.is_file():
        return str(executable)

    cache_root.mkdir(parents=True, exist_ok=True)
    archive = cache_root / f"gradle-{version}-bin.zip"
    base_url = f"https://services.gradle.org/distributions/gradle-{version}-bin.zip"
    try:
        if not archive.is_file():
            request = urllib.request.Request(base_url, headers={"User-Agent": "ERRORoX-OSINT"})
            with urllib.request.urlopen(request, timeout=60) as response, archive.open("wb") as target:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    target.write(chunk)

        request = urllib.request.Request(base_url + ".sha256", headers={"User-Agent": "ERRORoX-OSINT"})
        with urllib.request.urlopen(request, timeout=20) as response:
            expected = response.read(256).decode("ascii", errors="ignore").strip().split()[0].lower()
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if not re.fullmatch(r"[0-9a-f]{64}", expected) or digest != expected:
            archive.unlink(missing_ok=True)
            raise RuntimeError("Контрольная сумма Gradle не совпала с официальной.")

        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(cache_root)
        if not executable.is_file():
            raise RuntimeError("В архиве не найден исполняемый файл Gradle.")
        executable.chmod(executable.stat().st_mode | 0o111)
        return str(executable)
    except Exception as exc:
        raise RuntimeError(
            "Не удалось подготовить отдельный Gradle 8.9. Системный /usr/bin/gradle "
            "не используется, чтобы обойти ошибку отсутствующего jspecify.jar. "
            f"Проверьте интернет-доступ к services.gradle.org: {exc}"
        ) from exc


def _managed_jdk17():
    """Find or provision an isolated Temurin JDK 17 without changing system Java."""
    import hashlib
    import platform
    import tarfile
    import urllib.request

    cache_root = Path.home() / ".cache" / "errorox" / "java"
    home = cache_root / "jdk-17"
    java_bin = home / "bin" / "java"
    if java_bin.is_file():
        return home

    candidates = [
        Path("/usr/lib/jvm/java-17-openjdk-amd64"),
        Path("/usr/lib/jvm/java-17-openjdk"),
        Path("/usr/lib/jvm/temurin-17-jdk-amd64"),
        Path("/opt/java/openjdk"),
    ]
    for candidate in candidates:
        executable = candidate / "bin" / "java"
        if executable.is_file():
            try:
                result = subprocess.run([str(executable), "-version"], capture_output=True, text=True, timeout=10)
                text_version = result.stderr or result.stdout
                match = re.search(r'version "(\\d+)', text_version)
                if result.returncode == 0 and match and int(match.group(1)) == 17:
                    return candidate
            except Exception:
                pass

    machine = platform.machine().lower()
    arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "aarch64", "arm64": "aarch64"}.get(machine)
    if not arch:
        raise RuntimeError(f"Не удалось определить архитектуру для установки JDK 17: {machine}")
    cache_root.mkdir(parents=True, exist_ok=True)
    archive = cache_root / f"temurin-17-{arch}.tar.gz"
    api = f"https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture={arch}&heap_size=normal&image_type=jdk&jvm_impl=hotspot&os=linux&page_size=1"
    try:
        request = urllib.request.Request(api, headers={"User-Agent": "ERRORoX-OSINT"})
        with urllib.request.urlopen(request, timeout=30) as response:
            assets = json.loads(response.read().decode("utf-8"))
        package = assets[0]["binary"]["package"]
        download_url = package["link"]
        expected = package["checksum"].lower()
        if not archive.is_file():
            request = urllib.request.Request(download_url, headers={"User-Agent": "ERRORoX-OSINT"})
            with urllib.request.urlopen(request, timeout=90) as response, archive.open("wb") as target:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    target.write(chunk)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if not re.fullmatch(r"[0-9a-f]{64}", expected) or digest != expected:
            archive.unlink(missing_ok=True)
            raise RuntimeError("SHA-256 архива JDK 17 не совпала с контрольной суммой Adoptium.")

        staging = cache_root / "extracting"
        if staging.exists():
            import shutil
            shutil.rmtree(staging)
        staging.mkdir(parents=True)
        with tarfile.open(archive, "r:gz") as bundle:
            root = staging.resolve()
            for member in bundle.getmembers():
                target = (staging / member.name).resolve()
                if target != root and root not in target.parents:
                    raise RuntimeError("Архив JDK содержит недопустимый путь.")
            bundle.extractall(staging)
        extracted = next((p for p in staging.iterdir() if p.is_dir() and (p / "bin" / "java").is_file()), None)
        if extracted is None:
            raise RuntimeError("В архиве Adoptium не найден JDK 17.")
        if home.exists():
            import shutil
            shutil.rmtree(home)
        extracted.rename(home)
        import shutil
        shutil.rmtree(staging, ignore_errors=True)
        return home
    except Exception as exc:
        raise RuntimeError(
            "Не удалось автоматически подготовить отдельный JDK 17 от Eclipse Adoptium. "
            f"Проверьте интернет-доступ к api.adoptium.net и GitHub Releases: {exc}"
        ) from exc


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

    jdk_home = _managed_jdk17()
    build_env = os.environ.copy()
    build_env["JAVA_HOME"] = str(jdk_home)
    build_env["PATH"] = str(jdk_home / "bin") + os.pathsep + build_env.get("PATH", "")

    gradle = _managed_gradle()
    version = _run([gradle, "--version"], 45, env=build_env)
    match = re.search(r"Gradle\s+(\d+\.\d+)", version)
    if not match or tuple(map(int, match.group(1).split("."))) < (8, 9):
        raise RuntimeError("Для сборки Android-компаньона требуется Gradle 8.9 или новее.")

    # GUI-launched applications often do not inherit ANDROID_HOME from the shell.
    # Resolve the SDK from environment variables and common Linux/Android Studio paths.
    sdk_candidates = [
        build_env.get("ANDROID_HOME"),
        build_env.get("ANDROID_SDK_ROOT"),
        str(Path.home() / "Android" / "Sdk"),
        str(Path.home() / "Android" / "sdk"),
        str(Path.home() / ".android" / "sdk"),
        "/opt/android-sdk",
        "/usr/lib/android-sdk",
        "/usr/local/android-sdk",
        "/usr/share/android-sdk",
    ]
    sdk = None
    checked_sdk_paths = []
    for candidate in sdk_candidates:
        if not candidate:
            continue
        candidate_path = Path(candidate).expanduser()
        try:
            resolved = candidate_path.resolve()
        except OSError:
            continue
        if str(resolved) in checked_sdk_paths:
            continue
        checked_sdk_paths.append(str(resolved))
        if (resolved / "platforms" / "android-35" / "android.jar").is_file():
            sdk = str(resolved)
            break

    if not sdk:
        checked = ", ".join(checked_sdk_paths) or "стандартные каталоги Linux"
        raise RuntimeError(
            "Android SDK не найден или в нём отсутствует Android SDK Platform 35. "
            "Проверьте Android Studio → SDK Manager → Android 15 (API 35). "
            "Проверенные пути: " + checked
        )

    build_env["ANDROID_HOME"] = sdk
    build_env["ANDROID_SDK_ROOT"] = sdk
    # Gradle reads local.properties even when the app was launched without a shell environment.
    local_properties = COMPANION / "local.properties"
    sdk_property = "sdk.dir=" + sdk.replace("\\", "\\\\").replace(":", "\\:")
    current_properties = local_properties.read_text(encoding="utf-8") if local_properties.is_file() else ""
    lines = [line for line in current_properties.splitlines() if not line.strip().startswith("sdk.dir=")]
    lines.append(sdk_property)
    local_properties.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")

    _run([gradle, "assembleDebug"], timeout=600, cwd=COMPANION, env=build_env)
    if not APK.is_file():
        raise RuntimeError("Gradle завершил сборку, но debug APK не найден.")
    return APK

def _unescape_vcard(value):
    return (value.replace("\\n", " ").replace("\\N", " ")
            .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


def _clean_contact_text(value):
    """Normalize contact metadata and remove empty Android placeholder values."""
    value = str(value or "").strip()
    if value.casefold() in {"null", "none", "nil", "n/a"}:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def _unique_contact_values(values, phone=False):
    """Keep the first useful occurrence; phone duplicates compare by digits."""
    result, seen = [], set()
    for raw in values or []:
        value = _clean_contact_text(raw)
        if not value:
            continue
        key = re.sub(r"[^0-9]", "", value) if phone else value.casefold()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result


def _clean_note_text(value):
    """Normalize and deduplicate repeated Android note fragments and metadata labels."""
    source = str(value or "").replace("\r", "\n")
    # Some VCF/ADB paths leave escaped line breaks as literal backslash sequences.
    source = re.sub(r"\\[nN]", "\n", source)
    source = re.sub(r"\\[rR]", "\n", source)
    source = re.sub(r"\n{2,}", "\n", source)

    labels = (
        "Мессенджер/IM", "Псевдоним", "Заметки телефона", "Организация",
        "Должность", "Адреса", "День рождения", "Сайты", "Связь",
        "SIP-адрес", "Идентификатор",
    )
    label_pattern = re.compile(
        r"(?<![\w])(" + "|".join(re.escape(label) for label in labels) + r")\s*[:：]",
        re.I,
    )
    fragments = []
    # Split repeated metadata labels even if Android concatenated them on one line.
    for raw_line in source.split("\n"):
        matches = list(label_pattern.finditer(raw_line))
        if matches:
            for index, match in enumerate(matches):
                finish = matches[index + 1].start() if index + 1 < len(matches) else len(raw_line)
                fragment = raw_line[match.start():finish].strip(" ;,\t")
                if fragment:
                    fragments.append(fragment)
        else:
            fragments.append(raw_line)

    result, seen = [], set()
    for fragment in fragments:
        line = re.sub(r"\s+", " ", fragment).strip(" ;,\t")
        if not line or line.casefold() in {"null", "none", "nil", "n/a"}:
            continue

        # Remove the generic Android wrapper so the actual field is stored once.
        line = re.sub(r"^Заметки телефона\s*[:：]\s*", "", line, flags=re.I).strip()
        if not line or re.fullmatch(r"(?:null|none|nil|n/?a)", line, re.I):
            continue

        # Deduplicate messenger entries by phone digits, regardless of spacing/format.
        messenger = re.match(r"^Мессенджер/IM\s*[:：]\s*(.+)$", line, re.I)
        if messenger:
            messenger_value = messenger.group(1).strip()
            digits = re.sub(r"\D", "", messenger_value)
            key = "messenger:" + (digits if digits else messenger_value.casefold())
        else:
            key = line.casefold()

        if key in seen:
            continue
        seen.add(key)
        result.append(line)

    return "\n".join(result)

def _parse_vcf(raw):
    """Parse standard VCF fields used by Android Contacts Provider."""
    cards = re.findall(r"BEGIN:VCARD[\s\S]*?END:VCARD", raw, flags=re.I)
    parsed = []
    for card in cards:
        card = re.sub(r"\r?\n[ \t]", "", card)
        item = {
            "phones": [], "emails": [], "name": "", "notes": "",
            "organization": "", "title": "", "addresses": [],
            "birthday": "", "websites": [], "nickname": "", "photo_b64": "",
        }
        for line in card.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.split(";", 1)[0].upper()
            value = _clean_contact_text(_unescape_vcard(value.strip()))
            if key == "FN":
                item["name"] = value
            elif key == "N" and not item["name"]:
                item["name"] = " ".join(reversed([p for p in value.split(";") if p]))
            elif key == "TEL" and value:
                item["phones"].append(value)
            elif key == "EMAIL" and value:
                item["emails"].append(value)
            elif key == "ORG" and value:
                item["organization"] = value.replace(";", " / ")
            elif key == "TITLE" and value:
                item["title"] = value
            elif key == "ADR" and value:
                address = ", ".join(part for part in value.split(";") if part)
                if address:
                    item["addresses"].append(address)
            elif key == "BDAY" and value:
                item["birthday"] = value
            elif key == "URL" and value:
                item["websites"].append(value)
            elif key == "NICKNAME" and value:
                item["nickname"] = value
            elif key == "NOTE" and value:
                item["notes"] = (item["notes"] + "\n" + value).strip()
            elif key == "PHOTO" and value and not item.get("photo_b64"):
                item["photo_b64"] = re.sub(r"\s+", "", value)
        item["phones"] = _unique_contact_values(item["phones"], phone=True)
        item["emails"] = _unique_contact_values(item["emails"])
        item["addresses"] = _unique_contact_values(item["addresses"])
        item["websites"] = _unique_contact_values(item["websites"])
        item["notes"] = _clean_note_text(item["notes"])
        if (
            item["name"] or item["phones"] or item["emails"] or item["notes"]
            or item["organization"] or item["title"] or item["addresses"]
            or item["birthday"] or item["websites"] or item["nickname"] or item["photo_b64"]
        ):
            parsed.append(item)
    return parsed



def _save_imported_contact_photo(person_id, photo_b64, investigation_id):
    """Persist an Android contact photo as a normal PeopleDB media attachment."""
    encoded = re.sub(r"\s+", "", str(photo_b64 or ""))
    if not encoded or len(encoded) > 12 * 1024 * 1024:
        return None
    try:
        content = base64.b64decode(encoded, validate=True)
    except Exception:
        logger.warning("Invalid base64 contact photo for person %s", person_id)
        return None
    if not content or len(content) > 8 * 1024 * 1024:
        return None
    if content.startswith(b"\xff\xd8\xff"):
        filename, media_type = "android-contact.jpg", "image/jpeg"
    elif content.startswith(b"\x89PNG\r\n\x1a\n"):
        filename, media_type = "android-contact.png", "image/png"
    elif content.startswith((b"GIF87a", b"GIF89a")):
        filename, media_type = "android-contact.gif", "image/gif"
    else:
        return None
    attachment = save_attachment_bytes(
        content, filename, investigation_id=investigation_id,
        source_tool="android-contacts", allow_large=False,
    )
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM person_media WHERE person_id=? AND source_key='android-contact-photo' LIMIT 1",
            (person_id,),
        ).fetchone()
        if existing:
            media_id = int(existing["id"])
            conn.execute(
                """UPDATE person_media SET attachment_id=?, media_type=?, original_name=?,
                   caption='Фото из контактов Android', created_at=datetime('now')
                   WHERE id=?""",
                (attachment["id"], media_type, filename, media_id),
            )
        else:
            cur = conn.execute(
                """INSERT INTO person_media
                   (person_id, attachment_id, media_type, original_name, caption, created_at, source_key)
                   VALUES (?, ?, ?, ?, 'Фото из контактов Android', datetime('now'), 'android-contact-photo')""",
                (person_id, attachment["id"], media_type, filename),
            )
            media_id = int(cur.lastrowid)
        conn.execute(
            """UPDATE people SET avatar=?, updated_at=datetime('now')
               WHERE id=? AND (
                   COALESCE(TRIM(avatar), '')=''
                   OR avatar IN (
                       SELECT CAST(id AS TEXT) FROM person_media
                       WHERE person_id=? AND source_key='android-contact-photo'
                   )
               )""",
            (str(media_id), person_id, person_id),
        )
    return media_id

def _phone_metadata(phone):
    """Return best-effort numbering metadata; carrier is explicitly an estimate."""
    try:
        import phonenumbers
        from phonenumbers import carrier

        parsed = phonenumbers.parse(phone, None)
        if not phonenumbers.is_possible_number(parsed):
            return {}
        region = phonenumbers.region_code_for_number(parsed) or ""
        country_names = {
            "TJ": "Таджикистан", "RU": "Россия", "DE": "Германия",
            "US": "США", "GB": "Великобритания", "KZ": "Казахстан",
            "UZ": "Узбекистан", "KG": "Кыргызстан", "UA": "Украина",
        }
        country = country_names.get(region) or region
        operator = carrier.name_for_number(parsed, "ru") or ""
        result = {}
        if country:
            result["country"] = country
        if operator:
            result["operator"] = operator
        return result
    except Exception:
        return {}

def _import_vcf(serial, raw, source_device=None):
    active_id = list_investigations().get("active_id")
    contacts = _parse_vcf(raw)
    imported = updated = metadata_contacts = 0
    skipped = []
    empty_contacts_removed = 0
    photos_imported = 0

    # Remove only legacy Android-import placeholders that contain absolutely
    # no profile data. Keep named contacts and every record with any user data.
    with get_db() as conn:
        empty_rows = conn.execute(
            """SELECT p.id
               FROM people p
               WHERE p.investigation_id IS ?
                 AND p.full_name LIKE 'Без имени (контакт %'
                 AND COALESCE(TRIM(p.phone), '') = ''
                 AND COALESCE(TRIM(p.email), '') = ''
                 AND COALESCE(TRIM(p.notes), '') = ''
                 AND COALESCE(TRIM(p.operator), '') = ''
                 AND COALESCE(TRIM(p.address), '') = ''
                 AND COALESCE(TRIM(p.country), '') = ''
                 AND COALESCE(TRIM(p.city), '') = ''
                 AND COALESCE(TRIM(p.region), '') = ''
                 AND COALESCE(TRIM(p.legacy_max), '') = ''
                 AND COALESCE(TRIM(p.bank), '') = ''
                 AND COALESCE(p.age, 0) = 0
                 AND COALESCE(p.is_favorite, 0) = 0
                 AND COALESCE(TRIM(p.avatar), '') = ''
                 AND EXISTS (
                     SELECT 1 FROM person_sources src
                     WHERE src.person_id=p.id AND src.source_type='adb'
                 )
                 AND NOT EXISTS (
                     SELECT 1 FROM person_sources src
                     WHERE src.person_id=p.id AND src.source_type<>'adb'
                 )
                 AND NOT EXISTS (SELECT 1 FROM person_identifiers i WHERE i.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_extra_phones ep WHERE ep.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_records rec WHERE rec.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_media med WHERE med.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_social_profiles sp WHERE sp.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_aliases al WHERE al.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_reminders rem WHERE rem.person_id=p.id)
                 AND NOT EXISTS (SELECT 1 FROM person_import_history h WHERE h.person_id=p.id)
                 AND NOT EXISTS (
                     SELECT 1 FROM person_relationships rel
                     WHERE rel.person_id=p.id OR rel.related_person_id=p.id
                 )
               ORDER BY p.id"""
        , (active_id,)).fetchall()
    for empty_row in empty_rows:
        if delete_person(empty_row["id"], active_id):
            empty_contacts_removed += 1

    for contact_index, item in enumerate(contacts, start=1):
        try:
            phones = _unique_contact_values(item.get("phones", []), phone=True)
            emails = _unique_contact_values(item.get("emails", []))
            phone = phones[0][:80] if phones else ""
            normalized = re.sub(r"[^0-9+]", "", phone)
            normalized_digits = re.sub(r"[^0-9]", "", normalized)
            normalized_email = emails[0].casefold() if emails else ""
            if phones and not normalized_digits:
                skipped.append({
                    "contact": item.get("name") or f"Контакт {contact_index}",
                    "reason": "Номер не содержит цифр; невозможно безопасно проверить дубликат.",
                })
                continue

            raw_name = re.sub(r"\s+", " ", str(item.get("name") or "")).strip()
            if len(raw_name) >= 2:
                name = raw_name
            elif raw_name:
                name = f"Контакт «{raw_name}» ({phone or normalized_email})"
            else:
                name = normalized or normalized_email
            if len(name.strip()) < 2:
                name = f"Контакт с фото {contact_index}" if item.get("photo_b64") else f"Без имени (контакт {contact_index})"
            name = name[:180]

            details = []
            if item.get("organization"):
                details.append("Организация: " + item["organization"])
            if item.get("title"):
                details.append("Должность: " + item["title"])
            if _clean_contact_text(item.get("nickname")):
                details.append("Псевдоним: " + _clean_contact_text(item["nickname"]))
            if item.get("addresses"):
                details.append("Адреса: " + " | ".join(item["addresses"]))
            if item.get("birthday"):
                details.append("День рождения: " + item["birthday"])
            if item.get("websites"):
                details.append("Сайты: " + " | ".join(item["websites"]))
            if _clean_note_text(item.get("notes")):
                details.append("Заметки телефона: " + _clean_note_text(item["notes"]))

            # A contact with no name, phone, email or other meaningful fields
            # is an empty address-book row and must never become a PeopleDB person.
            if not any((raw_name, phones, emails, details, item.get("photo_b64"))):
                skipped.append({
                    "contact": f"Контакт {contact_index}",
                    "reason": "Пустой контакт: нет имени, телефона, email и дополнительных данных.",
                })
                continue

            numbering = _phone_metadata(phone)
            metadata_note = _clean_note_text("\n".join(details))
            if metadata_note:
                metadata_contacts += 1

            with get_db() as conn:
                row = None
                # Check every imported phone, not only the first one. This also
                # catches an existing number stored as a secondary phone.
                for candidate_phone in (phones or [""]):
                    candidate_normalized = re.sub(r"[^0-9+]", "", candidate_phone)
                    candidate_digits = re.sub(r"[^0-9]", "", candidate_normalized)
                    row = conn.execute(
                        """SELECT p.id, p.full_name, p.phone, p.email, p.notes,
                                  p.operator, p.address, p.country, p.birth_date
                           FROM people p
                           LEFT JOIN person_identifiers i ON i.person_id=p.id
                           WHERE p.investigation_id IS ?
                             AND (
                               (i.kind='phone' AND ?<>'' AND i.normalized_value=?)
                               OR (i.kind='email' AND ?<>'' AND i.normalized_value=?)
                               OR (
                                 ?<>'' AND p.phone IS NOT NULL AND p.phone<>''
                                 AND replace(replace(replace(replace(replace(p.phone,' ',''),'-',''),'(',''),')',''),'+','')
                                     LIKE ?
                               )
                               OR (
                                 ?<>'' AND EXISTS (
                                   SELECT 1 FROM person_extra_phones ep
                                   WHERE ep.person_id=p.id
                                     AND replace(replace(replace(replace(replace(ep.phone,' ',''),'-',''),'(',''),')',''),'+','')
                                         LIKE ?
                                 )
                               )
                               OR (?<>'' AND lower(p.email)=?)
                             )
                           ORDER BY p.id LIMIT 1""",
                        (active_id, candidate_normalized, candidate_normalized,
                         normalized_email, normalized_email,
                         candidate_digits, "%" + candidate_digits[-9:],
                         candidate_digits, "%" + candidate_digits[-9:],
                         normalized_email, normalized_email),
                    ).fetchone()
                    if row:
                        break

                # Name-only contacts are valid records. Match them only when the
                # exact name (and birthday, when supplied) identifies one unique person.
                if not row and not phones and not emails and len(raw_name) >= 2:
                    name_matches = conn.execute(
                        """SELECT p.id, p.full_name, p.phone, p.email, p.notes,
                                  p.operator, p.address, p.country, p.birth_date
                           FROM people p
                           WHERE p.investigation_id IS ?
                             AND lower(trim(p.full_name))=lower(trim(?))
                             AND (?='' OR p.birth_date=?)""",
                        (active_id, name, str(item.get("birthday") or "")[:20],
                         str(item.get("birthday") or "")[:20]),
                    ).fetchall()
                    if len(name_matches) == 1:
                        row = name_matches[0]

            if row:
                person_id = row["id"]
                changes = {}
                if not row["phone"] and phone:
                    changes["phone"] = phone
                if not row["email"] and emails:
                    changes["email"] = emails[0]
                if len(str(row["full_name"] or "").strip()) < 2:
                    changes["full_name"] = name
                existing_notes = _clean_note_text(row["notes"])
                merged_notes = _clean_note_text("\n".join(part for part in (existing_notes, metadata_note) if part))
                if merged_notes != str(row["notes"] or "").strip():
                    changes["notes"] = merged_notes
                if not row["operator"] and numbering.get("operator"):
                    changes["operator"] = numbering["operator"]
                if not row["country"] and numbering.get("country"):
                    changes["country"] = numbering["country"]
                if not row["address"] and item.get("addresses"):
                    changes["address"] = item["addresses"][0][:500]
                if not row["birth_date"] and item.get("birthday"):
                    changes["birth_date"] = item["birthday"][:20]
                if changes:
                    update_person(person_id, changes, active_id)
                updated += 1
            else:
                person_id = create_person({
                    "full_name": name,
                    "phone": phone,
                    "email": emails[0] if emails else "",
                    "operator": numbering.get("operator", ""),
                    "country": numbering.get("country", ""),
                    "address": item.get("addresses", [""])[0][:500] if item.get("addresses") else "",
                    "birth_date": item.get("birthday", "")[:20],
                    "notes": metadata_note,
                    "identifiers": (
                        [{"kind": "phone", "value": value} for value in phones]
                        + [{"kind": "email", "value": value} for value in emails]
                        + [{"kind": "website", "value": value} for value in item.get("websites", [])]
                    ),
                    "confidence": "unverified",
                }, active_id)
                imported += 1

            with get_db() as conn:
                # Preserve ADB provenance only for direct device imports, not VCF uploads.
                if "прямой ADB" in str(serial):
                    source_device = source_device or {}
                    device_name = str(source_device.get("display_name") or "").strip() or " ".join(
                        str(source_device.get(key) or "").strip()
                        for key in ("manufacturer", "model")
                        if str(source_device.get(key) or "").strip()
                    ) or "Android"
                    adb_source_note = (
                        "Импорт контактов с Android-устройства: " + device_name
                    )
                    # Replace every old ADB label for this device/person, including
                    # legacy labels that exposed the opaque ADB serial in the title.
                    conn.execute(
                        """UPDATE person_sources
                           SET source_note=?
                           WHERE person_id=? AND source_type='adb'""",
                        (adb_source_note, person_id),
                    )
                    conn.execute(
                        """INSERT INTO person_sources
                           (person_id, investigation_id, source_type, source_url, source_note, confidence, observed_at)
                           SELECT ?, ?, 'adb', '', ?, 'unverified', datetime('now')
                           WHERE NOT EXISTS (
                               SELECT 1 FROM person_sources
                               WHERE person_id=? AND source_type='adb' AND source_note=?
                           )""",
                        (person_id, active_id, adb_source_note, person_id, adb_source_note),
                    )
                for extra in phones:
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
                for website in item.get("websites", []):
                    value = str(website).strip()
                    if value:
                        conn.execute(
                            """INSERT OR IGNORE INTO person_identifiers
                               (person_id,kind,value,normalized_value,confidence)
                               VALUES (?,'website',?,?,'unverified')""",
                            (person_id, value[:500], value.casefold()),
                        )
            if item.get("photo_b64"):
                if _save_imported_contact_photo(person_id, item["photo_b64"], active_id):
                    photos_imported += 1

        except Exception as exc:
            skipped.append({
                "contact": item.get("name") or (item.get("phones") or [f"Контакт {contact_index}"])[0],
                "reason": str(exc)[:500],
            })
            logger.exception(
                "Android contact import skipped: device=%s contact_index=%s name=%r phones=%r",
                serial, contact_index, item.get("name"), item.get("phones"),
            )
            continue

    field_counts = {
        "contacts": len(contacts),
        "phone_numbers": sum(len(item.get("phones", [])) for item in contacts),
        "emails": sum(len(item.get("emails", [])) for item in contacts),
        "addresses": sum(len(item.get("addresses", [])) for item in contacts),
        "websites": sum(len(item.get("websites", [])) for item in contacts),
        "birthdays": sum(bool(item.get("birthday")) for item in contacts),
        "organizations": sum(bool(item.get("organization")) for item in contacts),
        "job_titles": sum(bool(item.get("title")) for item in contacts),
        "nicknames": sum(bool(item.get("nickname")) for item in contacts),
        "notes": sum(bool(_clean_note_text(item.get("notes"))) for item in contacts),
        "photo_contacts": sum(bool(item.get("photo_b64")) for item in contacts),
    }
    return {
        "total": len(contacts),
        "imported": imported,
        "updated": updated,
        "skipped": len(skipped),
        "metadata_contacts": metadata_contacts,
        "empty_contacts_removed": empty_contacts_removed,
        "photos_imported": photos_imported,
        "field_counts": field_counts,
        "skipped_contacts": skipped[:100],
        "summary": f"Добавлено: {imported}, обновлено: {updated}, пропущено: {len(skipped)}, пустых контактов удалено: {empty_contacts_removed}, с дополнительными данными: {metadata_contacts}",
    }



def _adb_export_contacts_vcf(serial):
    """Read Android Contacts Provider through the authorized ADB shell; install nothing."""
    adb = _adb()
    projection = (
        "_id:contact_id:mimetype:data1:data2:data3:data4:data5:data6:"
        "data7:data8:data9:data10:data11:data12:data13:data14"
    )
    try:
        result = subprocess.run(
            [adb, "-s", serial, "shell", "content", "query",
             "--uri", "content://com.android.contacts/data",
             "--projection", projection],
            capture_output=True, text=True, timeout=90, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Android не ответил на запрос контактов через ADB за 90 секунд.") from exc

    output = (result.stdout or "").strip()
    error = (result.stderr or "").strip()
    if result.returncode != 0 or re.search(
        r"SecurityException|Permission Denial|Permission denial|not allowed",
        output + "\n" + error, re.I,
    ):
        detail = (error or output or f"Код завершения {result.returncode}")[:900]
        raise RuntimeError(
            "Android запретил ADB-доступ к системной адресной книге. "
            "Это ограничение Android: ADB не может выдать себе READ_CONTACTS. "
            "Без установки приложения или root-доступа используй штатный экспорт "
            "контактов в .vcf на телефоне и загрузи файл в OSINT Panel. "
            "Ответ Android: " + detail
        )

    # Parse one Cursor row per line; preserve commas inside field values.
    grouped = {}
    row_pattern = re.compile(r"(?m)^Row:\s*\d+\s+(.*)$")
    field_pattern = re.compile(r",\s*([A-Za-z_][A-Za-z0-9_]*)=")
    for match in row_pattern.finditer(output):
        row_text = match.group(1)
        fields = {}
        starts = list(field_pattern.finditer(row_text))
        first = re.match(r"([A-Za-z_][A-Za-z0-9_]*)=", row_text)
        if first:
            starts.insert(0, first)
        for index, field_match in enumerate(starts):
            key = field_match.group(1)
            value_start = field_match.end()
            value_end = starts[index + 1].start() if index + 1 < len(starts) else len(row_text)
            fields[key] = row_text[value_start:value_end].strip()
        contact_id = fields.get("contact_id", "")
        mimetype = fields.get("mimetype", "")
        if not contact_id or not mimetype:
            continue
        item = grouped.setdefault(contact_id, {
            "name": "", "phones": [], "emails": [], "organization": "",
            "title": "", "addresses": [], "birthday": "", "websites": [],
            "nickname": "", "notes": [],
        })
        value = _clean_contact_text(fields.get("data1", ""))
        if not value:
            continue
        if mimetype.endswith("/name"):
            item["name"] = value
        elif mimetype.endswith("/phone_v2"):
            item["phones"].append(value)
        elif mimetype.endswith("/email_v2"):
            item["emails"].append(value)
        elif mimetype.endswith("/organization"):
            item["organization"] = value
            item["title"] = _clean_contact_text(fields.get("data4", "")) or item["title"]
        elif mimetype.endswith("/postal-address_v2"):
            item["addresses"].append(value)
        elif mimetype.endswith("/website"):
            item["websites"].append(value)
        elif mimetype.endswith("/nickname"):
            item["nickname"] = value
        elif mimetype.endswith("/note"):
            item["notes"].append(value)
        elif mimetype.endswith("/contact_event") and fields.get("data2") == "3":
            item["birthday"] = value

    def vcf_escape(value):
        return (str(value or "").replace("\\", "\\\\").replace("\r", "")
                .replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;"))

    cards = []
    for item in grouped.values():
        lines = ["BEGIN:VCARD", "VERSION:3.0"]
        if item["name"]:
            lines.append("FN:" + vcf_escape(item["name"]))
            lines.append("N:" + vcf_escape(item["name"]) + ";;;;")
        for phone in _unique_contact_values(item["phones"], phone=True):
            lines.append("TEL:" + vcf_escape(phone))
        for email in _unique_contact_values(item["emails"]):
            lines.append("EMAIL:" + vcf_escape(email))
        if item["organization"]:
            lines.append("ORG:" + vcf_escape(item["organization"]))
        if item["title"]:
            lines.append("TITLE:" + vcf_escape(item["title"]))
        for address in _unique_contact_values(item["addresses"]):
            lines.append("ADR:;;" + vcf_escape(address) + ";;;;")
        if item["birthday"]:
            lines.append("BDAY:" + vcf_escape(item["birthday"]))
        for website in _unique_contact_values(item["websites"]):
            lines.append("URL:" + vcf_escape(website))
        if item["nickname"]:
            lines.append("NICKNAME:" + vcf_escape(item["nickname"]))
        notes = _clean_note_text("\n".join(item["notes"]))
        if notes:
            lines.append("NOTE:" + vcf_escape(notes))
        lines.append("END:VCARD")
        cards.append("\r\n".join(lines))
    if not cards and output and not re.search(r"No result found|0 rows?", output, re.I):
        raise RuntimeError(
            "ADB выполнил запрос, но формат ответа Android не распознан. "
            "Контакты не импортированы; можно использовать штатный экспорт VCF."
        )
    return "\r\n".join(cards)

def _sync_one_unlocked(serial):
    adb = _adb()
    apk = _build_apk()
    _run([adb, "-s", serial, "install", "-r", str(apk)], timeout=90)
    _run([adb, "-s", serial, "shell", "am", "start", "-n", PACKAGE + "/.MainActivity"], 20)
    permission_deadline = time.time() + 60
    permission_state = ""
    while time.time() < permission_deadline:
        permission_state = _run(
            [adb, "-s", serial, "shell", "pm", "check-permission",
             "android.permission.READ_CONTACTS", PACKAGE], 10
        ).strip().lower()
        if permission_state == "granted":
            break
        time.sleep(1)
    if permission_state != "granted":
        raise RuntimeError(
            "На телефоне разреши приложению ERRORoX Contacts доступ к контактам, "
            "затем повтори импорт."
        )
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
    device = next((item for item in _devices() if item.get("serial") == serial), {})
    result = _import_vcf(serial + " (прямой ADB)", raw, source_device=device)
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
    # Companion-based automatic sync is intentionally disabled; no app is installed on phones.
    _WATCH_ENABLED = False

    @app.get("/api/android/devices")
    def android_devices_list():
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        try:
            return jsonify({"success": True, "devices": _devices(), "watching": _WATCH_ENABLED})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc), "devices": [], "watching": _WATCH_ENABLED}), 503

    @app.post("/api/android/devices/<path:serial>/diagnostics")
    def android_device_diagnostics(serial):
        """Probe Android content providers without reading personal record contents."""
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        device_id = str(serial or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", device_id):
            return jsonify({"success": False, "error": "Некорректный ADB ID устройства."}), 400
        try:
            devices = {str(d["serial"]).strip(): d for d in _devices()}
            device = devices.get(device_id)
            if not device:
                return jsonify({"success": False, "error": "Устройство не обнаружено ADB."}), 404
            if str(device.get("state", "")).strip() != "device":
                return jsonify({"success": False, "error": "Устройство не авторизовано или недоступно. Подтвердите USB-отладку на телефоне."}), 409
            adb = _adb()
        except Exception as exc:
            return jsonify({"success": False, "error": "Не удалось подготовить ADB: " + str(exc)}), 500

        providers = [
            ("contacts", "Контакты и дополнительные поля", "content://com.android.contacts/data", "_id:mimetype",
             "Контакты, номера, email, адреса, организации, даты, заметки и другие поля карточек."),
            ("calls", "Журнал звонков", "content://call_log/calls", "_id", 
             "Журнал вызовов обычно закрыт разрешением READ_CALL_LOG."),
            ("sms", "SMS", "content://sms", "_id",
             "SMS обычно закрыты разрешением READ_SMS; проверка не читает текст сообщений."),
            ("mms", "MMS", "content://mms", "_id",
             "MMS обычно закрыты разрешением READ_SMS; проверка не читает содержимое."),
            ("calendar", "Календарь", "content://com.android.calendar/events", "_id",
             "События календаря могут быть закрыты разрешением календаря."),
            ("photos", "Фотографии", "content://media/external/images/media", "_id",
             "Проверяется только доступность медиатеки, изображения не читаются."),
            ("videos", "Видео", "content://media/external/video/media", "_id",
             "Проверяется только доступность медиатеки, видео не читаются."),
            ("audio", "Аудио", "content://media/external/audio/media", "_id",
             "Проверяется только доступность медиатеки, аудиофайлы не читаются."),
            ("downloads", "Загрузки", "content://downloads/my_downloads", "_id",
             "Доступ к загрузкам зависит от версии Android и владельца файлов."),
        ]
        results = []
        for key, title, uri, projection, explanation in providers:
            try:
                probe = subprocess.run(
                    [adb, "-s", device_id, "shell", "content", "query",
                     "--uri", uri, "--projection", projection],
                    capture_output=True, text=True, timeout=18, check=False,
                )
                output = (probe.stdout or "").strip()
                error = (probe.stderr or probe.stdout or "").strip()
                row_count = len(re.findall(r"(?m)^Row:\s*\d+", output))
                if probe.returncode == 0 and row_count:
                    status = "available"
                    detail = f"Android вернул {row_count} строк(и). Проверены только идентификаторы/типы, личное содержимое не считывалось."
                elif probe.returncode == 0:
                    status = "empty"
                    detail = "Запрос выполнен, но провайдер не вернул доступных записей."
                elif re.search(r"securityexception|permission denial|not allowed|requires .*permission", error, re.I):
                    status = "blocked"
                    detail = "Android запретил доступ этому ADB-процессу. Требуется разрешение или штатный экспорт."
                else:
                    status = "error"
                    detail = (error or f"Код завершения {probe.returncode}")[:500]
            except subprocess.TimeoutExpired:
                status, row_count, detail = "timeout", 0, "Проверка превысила 18 секунд."
            except Exception as exc:
                status, row_count, detail = "error", 0, str(exc)[:500]
            results.append({
                "id": key, "title": title, "status": status,
                "count": row_count if status == "available" else 0,
                "explanation": explanation, "detail": detail,
            })
        available = sum(1 for item in results if item["status"] == "available")
        return jsonify({
            "success": True, "device": device_id, "results": results,
            "available": available, "total": len(results),
            "privacy": "Проверка не извлекает содержимое SMS, звонков, фотографий, видео или календаря — только проверяет доступность провайдеров.",
        })

    @app.post("/api/android/devices/<path:serial>/direct-import")
    def android_device_direct_import(serial):
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        device_id = str(serial or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", device_id):
            return jsonify({"success": False, "error": "Некорректный ADB ID устройства."}), 400
        try:
            devices = {str(item.get("serial") or "").strip(): item for item in _devices()}
            device = devices.get(device_id)
            if not device:
                return jsonify({"success": False, "error": "Устройство не обнаружено ADB."}), 404
            if str(device.get("state") or "").strip() != "device":
                return jsonify({"success": False, "error": "Разблокируйте телефон и подтвердите USB-отладку."}), 409
            with _DEVICE_SYNC_LOCK:
                raw = _adb_export_contacts_vcf(device_id)
                result = _import_vcf(device_id + " (прямой ADB)", raw, source_device=device)
                with _LOCK:
                    _LAST_SYNC[device_id] = time.strftime("%Y-%m-%d %H:%M:%S")
                    _LAST_ERROR.pop(device_id, None)
                    _IMPORTED[device_id] = result["imported"] + result["updated"]
            return jsonify({"success": True, "result": result, "method": "adb-content-provider"})
        except Exception as exc:
            logger.exception("Android contact/photo import failed for %s", device_id)
            message = str(exc)
            with _LOCK:
                _LAST_ERROR[device_id] = message[:500]
            return jsonify({"success": False, "error": message}), 500

    @app.post("/api/android/import-vcf")
    def android_import_vcf():
        if not _local_only():
            return jsonify({"success": False, "error": "Доступно только локально."}), 403
        uploaded = request.files.get("file")
        if not uploaded or not uploaded.filename:
            return jsonify({"success": False, "error": "Выберите файл контактов .vcf."}), 400
        if not uploaded.filename.lower().endswith((".vcf", ".vcard")):
            return jsonify({"success": False, "error": "Поддерживаются только файлы .vcf и .vcard."}), 400
        raw_bytes = uploaded.read(8 * 1024 * 1024 + 1)
        if len(raw_bytes) > 8 * 1024 * 1024:
            return jsonify({"success": False, "error": "Файл превышает лимит 8 МБ."}), 413
        raw = raw_bytes.decode("utf-8-sig", errors="replace")
        if "BEGIN:VCARD" not in raw.upper():
            return jsonify({"success": False, "error": "В файле не найдены записи vCard (BEGIN:VCARD)."}), 400
        try:
            result = _import_vcf("VCF-файл: " + Path(uploaded.filename).name[:100], raw)
            return jsonify({"success": True, "result": result, "method": "vcf"})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 503

    @app.post("/api/android/devices/<path:serial>/sync")
    def android_legacy_sync_disabled(serial):
        return jsonify({"success": False, "error": "Установка Android-компаньона отключена. Используйте прямую попытку ADB или импорт VCF."}), 410

