"""Local Android device management for the OSINT Panel People Database."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from flask import jsonify, request

from db.database import get_db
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

    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not sdk:
        default_sdk = Path.home() / "Android" / "Sdk"
        if default_sdk.is_dir():
            sdk = str(default_sdk)
            os.environ["ANDROID_HOME"] = sdk
            os.environ["ANDROID_SDK_ROOT"] = sdk
    if not sdk:
        raise RuntimeError("Не найден Android SDK. Требуется Android SDK Platform 35.")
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
            "birthday": "", "websites": [], "nickname": "",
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
        item["phones"] = _unique_contact_values(item["phones"], phone=True)
        item["emails"] = _unique_contact_values(item["emails"])
        item["addresses"] = _unique_contact_values(item["addresses"])
        item["websites"] = _unique_contact_values(item["websites"])
        item["notes"] = _clean_note_text(item["notes"])
        if (
            item["name"] or item["phones"] or item["emails"] or item["notes"]
            or item["organization"] or item["title"] or item["addresses"]
            or item["birthday"] or item["websites"] or item["nickname"]
        ):
            parsed.append(item)
    return parsed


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
                name = f"Без имени (контакт {contact_index})"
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
            if not any((raw_name, phones, emails, details)):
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
                           OR (?<>'' AND lower(p.email)=?)
                         )
                       ORDER BY p.id LIMIT 1""",
                    (active_id, normalized, normalized, normalized_email, normalized_email,
                     normalized_digits, "%" + normalized_digits[-10:], normalized_email, normalized_email),
                ).fetchone()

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
    }
    return {
        "total": len(contacts),
        "imported": imported,
        "updated": updated,
        "skipped": len(skipped),
        "metadata_contacts": metadata_contacts,
        "empty_contacts_removed": empty_contacts_removed,
        "field_counts": field_counts,
        "skipped_contacts": skipped[:100],
        "summary": f"Добавлено: {imported}, обновлено: {updated}, пропущено: {len(skipped)}, пустых контактов удалено: {empty_contacts_removed}, с дополнительными данными: {metadata_contacts}",
    }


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

        # URL path parameters can contain encoded whitespace/newlines from ADB output.
        device_id = str(serial or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", device_id):
            return jsonify({"success": False, "error": "Некорректный идентификатор устройства после очистки пробелов."}), 400

        try:
            devices = {str(d["serial"]).strip(): d for d in _devices()}
            device = devices.get(device_id)
            if not device:
                return jsonify({"success": False, "error": "Устройство не обнаружено ADB. Обновите список устройств и подключите телефон заново."}), 404
            state = str(device.get("state", "")).strip()
            if state == "unauthorized":
                return jsonify({"success": False, "error": "Устройство не авторизовано: разблокируйте телефон и подтвердите RSA-ключ этого компьютера в запросе «Разрешить отладку по USB»."}), 409
            if state != "device":
                return jsonify({"success": False, "error": "Устройство недоступно для ADB. Текущее состояние: " + (state or "неизвестно") + "."}), 409
        except Exception as exc:
            logger.exception("ADB device discovery failed for %r", device_id)
            return jsonify({"success": False, "error": "Не удалось получить список ADB-устройств: " + str(exc)}), 500

        # Read all Contacts Provider data rows, not only phone rows.
        queries = [
            ("content://com.android.contacts/data",
             "contact_id:mimetype:data1:data2:data3:data4:data5:data6"),
            ("content://com.android.contacts/data/phones",
             "display_name:data1:contact_id"),
            ("content://contacts/phones/",
             "display_name:number:_id"),
        ]
        adb_output = ""
        adb_errors = []
        try:
            adb = _adb()
            for uri, projection in queries:
                command = [
                    adb, "-s", device_id, "shell", "content", "query",
                    "--uri", uri, "--projection", projection,
                ]
                try:
                    result = subprocess.run(
                        command, capture_output=True, text=True,
                        timeout=45, check=False,
                    )
                except subprocess.TimeoutExpired as exc:
                    detail = "Превышено время ожидания команды ADB (45 секунд)."
                    if exc.stderr:
                        detail += " STDERR: " + str(exc.stderr)
                    adb_errors.append(uri + ": " + detail)
                    logger.error("ADB query timeout for %s (%s): %s", device_id, uri, detail, exc_info=True)
                    continue
                except Exception as exc:
                    adb_errors.append(uri + ": " + str(exc))
                    logger.exception("ADB query execution failed for %s (%s)", device_id, uri)
                    continue

                if result.returncode != 0:
                    detail = (result.stderr or result.stdout or "").strip()
                    adb_errors.append(uri + ": " + (detail or "код завершения " + str(result.returncode)))
                    logger.error(
                        "ADB contacts query failed: device=%s uri=%s exit=%s stdout=%r stderr=%r",
                        device_id, uri, result.returncode, result.stdout, result.stderr,
                    )
                    continue

                adb_output = result.stdout or ""
                if adb_output.strip():
                    break
                adb_errors.append(uri + ": Android вернул пустой список.")
                logger.warning("ADB contacts query returned no rows: device=%s uri=%s", device_id, uri)

        except Exception as exc:
            logger.exception("ADB setup failed for %s", device_id)
            return jsonify({"success": False, "error": "Не удалось запустить ADB: " + str(exc)}), 500

        def parse_content_rows(output):
            rows = []
            for line in output.splitlines():
                row_text = re.sub(r"^Row:\s*\d+\s*", "", line.strip())
                if not row_text:
                    continue
                fields = {}
                matches = list(re.finditer(r"(?:^|,\s*)([A-Za-z0-9_]+)=", row_text))
                for pos, match in enumerate(matches):
                    value_start = match.end()
                    value_end = matches[pos + 1].start() if pos + 1 < len(matches) else len(row_text)
                    fields[match.group(1)] = row_text[value_start:value_end].strip().strip('"')
                rows.append(fields)
            return rows

        def vcard_escape(value):
            return (str(value or "").replace("\\", "\\\\")
                    .replace(";", "\\;").replace(",", "\\,")
                    .replace("\r", " ").replace("\n", " "))

        rows = parse_content_rows(adb_output)

        # The display name belongs to the Contacts table, not every Android Data provider.
        contact_names = {}
        try:
            names_result = subprocess.run(
                [adb, "-s", device_id, "shell", "content", "query",
                 "--uri", "content://com.android.contacts/contacts",
                 "--projection", "_id:display_name"],
                capture_output=True, text=True, timeout=30, check=False,
            )
            if names_result.returncode == 0:
                for name_row in parse_content_rows(names_result.stdout or ""):
                    contact_id = (name_row.get("_id") or "").strip()
                    display_name = (name_row.get("display_name") or "").strip()
                    if contact_id and display_name:
                        contact_names[contact_id] = display_name
            else:
                logger.warning("Could not read Android contact display names for %s: %s",
                               device_id, (names_result.stderr or names_result.stdout or "").strip())
        except Exception:
            logger.exception("Android contact display-name query failed for %s", device_id)

        # Start with every contact from the Android Contacts table, including
        # contacts that have a name but no phone, email, or other data rows.
        grouped = {
            contact_id: {
                "name": display_name,
                "phones": [],
                "emails": [],
                "lines": [],
            }
            for contact_id, display_name in contact_names.items()
        }
        for row_index, row in enumerate(rows, start=1):
            contact_id = (row.get("contact_id") or row.get("_id") or "").strip()
            key = contact_id or f"row-{row_index}"
            card = grouped.setdefault(key, {
                "name": (row.get("display_name") or contact_names.get(contact_id, "")).strip(),
                "phones": [], "emails": [], "lines": [],
            })
            mimetype = (row.get("mimetype") or "").lower()
            value = _clean_contact_text(row.get("data1") or row.get("number") or "")
            if not value:
                continue
            if "phone" in mimetype or (not mimetype and ("data1" in row or "number" in row)):
                if not any(re.sub(r"[^0-9]", "", old) == re.sub(r"[^0-9]", "", value) for old in card["phones"]):
                    card["phones"].append(value)
            elif "email" in mimetype:
                if value.casefold() not in {old.casefold() for old in card["emails"]}:
                    card["emails"].append(value)
            elif "organization" in mimetype:
                card["lines"].append("ORG:" + vcard_escape(value))
                if row.get("data4"):
                    card["lines"].append("TITLE:" + vcard_escape(row["data4"]))
                organization_details = []
                if row.get("data5"):
                    organization_details.append("Отдел: " + row["data5"])
                if row.get("data6"):
                    organization_details.append("Описание должности: " + row["data6"])
                if organization_details:
                    card["lines"].append("NOTE:" + vcard_escape(" | ".join(organization_details)))
            elif "postal-address" in mimetype:
                card["lines"].append("ADR:;;" + vcard_escape(value) + ";;;;")
            elif "event" in mimetype:
                if row.get("data2") == "3":
                    card["lines"].append("BDAY:" + vcard_escape(value))
                else:
                    card["lines"].append("NOTE:" + vcard_escape("Событие: " + value))
            elif "note" in mimetype:
                card["lines"].append("NOTE:" + vcard_escape(value))
            elif "website" in mimetype:
                card["lines"].append("URL:" + vcard_escape(value))
            elif "nickname" in mimetype:
                card["lines"].append("NICKNAME:" + vcard_escape(value))
            elif "im" in mimetype:
                protocol = _clean_contact_text(row.get("data5") or row.get("data2") or "")
                im_value = value + (" (" + protocol + ")" if protocol else "")
                line = "NOTE:" + vcard_escape("Мессенджер/IM: " + im_value)
                if line.casefold() not in {old.casefold() for old in card["lines"]}:
                    card["lines"].append(line)
            elif "sip_address" in mimetype:
                line = "NOTE:" + vcard_escape("SIP-адрес: " + value)
                if line.casefold() not in {old.casefold() for old in card["lines"]}:
                    card["lines"].append(line)
            elif "identity" in mimetype:
                line = "NOTE:" + vcard_escape("Идентификатор: " + value)
                if line.casefold() not in {old.casefold() for old in card["lines"]}:
                    card["lines"].append(line)
            elif "relation" in mimetype:
                line = "NOTE:" + vcard_escape("Связь: " + value)
                if line.casefold() not in {old.casefold() for old in card["lines"]}:
                    card["lines"].append(line)

        cards = []
        for card in grouped.values():
            card["phones"] = _unique_contact_values(card["phones"], phone=True)
            card["emails"] = _unique_contact_values(card["emails"])
            card["lines"] = list(dict.fromkeys(
                line for line in card["lines"]
                if _clean_contact_text(line.split(":", 1)[-1]) and line.casefold() not in {"note:null", "nickname:null"}
            ))
            if not card["name"] and not card["phones"] and not card["emails"] and not card["lines"]:
                continue
            cards.extend(["BEGIN:VCARD", "VERSION:3.0",
                          "FN:" + vcard_escape(card["name"] or (card["phones"][0] if card["phones"] else "Контакт без имени"))])
            cards.extend("TEL:" + vcard_escape(value) for value in card["phones"])
            cards.extend("EMAIL:" + vcard_escape(value) for value in card["emails"])
            cards.extend(card["lines"])
            cards.append("END:VCARD")
        raw = "\r\n".join(cards)

        if not raw:
            details = " | ".join(adb_errors)
            lower = details.lower()
            if "securityexception" in lower or "permission denial" in lower or "read_contacts" in lower or "permission" in lower:
                message = (
                    "Android отклонил доступ к контактам (SecurityException / READ_CONTACTS). "
                    "Обычный ADB shell не имеет разрешения на чтение контактов. "
                    "Альтернативный URI также не предоставил доступ. "
                    "Используйте экспорт контактов в VCF либо приложение-компаньон с явно выданным разрешением."
                )
                status = 403
            elif rows:
                message = "ADB получил строки от Android, но не нашёл телефонных номеров. Проверьте формат ответа Contacts Provider."
                status = 422
            else:
                message = "Оба способа чтения не вернули контакты. Подробности: " + (details or "Android вернул пустой ответ.")
                status = 502
            logger.error("Direct contacts import failed for %s: %s", device_id, message)
            with _LOCK:
                _LAST_ERROR[device_id] = message[:500]
            return jsonify({"success": False, "error": message, "adb_errors": adb_errors}), status

        # Keep database import isolated so its traceback is distinguishable from ADB failures.
        try:
            imported = _import_vcf(device_id + " (прямой ADB)", raw, source_device=device)
            with _LOCK:
                _LAST_SYNC[device_id] = time.strftime("%Y-%m-%d %H:%M:%S")
                _LAST_ERROR.pop(device_id, None)
                _IMPORTED[device_id] = imported["imported"] + imported["updated"]
            return jsonify({"success": True, "result": imported, "method": "adb"})
        except Exception as exc:
            logger.exception("Contacts database import failed for device %s: %s", device_id, exc)
            message = "ADB прочитал контакты, но запись в базу завершилась ошибкой: " + str(exc)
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

