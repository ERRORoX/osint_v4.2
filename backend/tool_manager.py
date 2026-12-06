"""Inventory and managed installation for OSINT tool dependencies.

Python packages are installed into the interpreter running the panel. Known
system binaries are installed with the host OS package manager; privileged
operations use sudo -n first and pkexec as a desktop-authenticated fallback.
"""
import importlib.metadata
import ctypes.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = {
    "maigret": ["maigret"],
    "sherlock": ["sherlock-project"],
    "blackbird": ["aiohttp", "python-dotenv", "rich", "reportlab"],
    "social-analyzer": ["beautifulsoup4", "tld", "termcolor", "langdetect", "requests", "lxml", "galeodes"],
}
# Binary name -> package name for common Linux distributions.
SYSTEM = {
    "domain-search": ["whois"],
    "subfinder": ["subfinder"],
    "dnsx": ["dnsx"],
    "photo-workspace": ["tesseract", "libzbar"],
    "nmap": ["nmap"],
}
PACKAGE_NAMES = {
    "whois": {"apt": "whois", "dnf": "whois", "pacman": "whois", "zypper": "whois", "apk": "whois"},
    "subfinder": {"apt": "subfinder", "dnf": "subfinder", "pacman": "subfinder", "zypper": "subfinder", "apk": "subfinder"},
    "dnsx": {"apt": "dnsx", "dnf": "dnsx", "pacman": "dnsx", "zypper": "dnsx", "apk": "dnsx"},
    "gau": {"apt": "getallurls", "dnf": "gau", "pacman": "gau", "zypper": "gau", "apk": "gau", "brew": "gau"},
    "nmap": {"apt": "nmap", "dnf": "nmap", "pacman": "nmap", "zypper": "nmap", "apk": "nmap"},
    "exiftool": {"apt": "libimage-exiftool-perl", "dnf": "perl-Image-ExifTool", "pacman": "perl-image-exiftool", "zypper": "perl-Image-ExifTool", "apk": "perl-image-exiftool"},
    "tesseract": {"apt": "tesseract-ocr", "dnf": "tesseract", "pacman": "tesseract", "zypper": "tesseract-ocr", "apk": "tesseract-ocr"},
    "tesseract-lang-rus": {"apt": "tesseract-ocr-rus", "dnf": "tesseract-langpack-rus", "pacman": "tesseract-data-rus", "zypper": "tesseract-ocr-traineddata-rus", "apk": "tesseract-ocr-data-rus"},
    "tesseract-lang-eng": {"apt": "tesseract-ocr-eng", "dnf": "tesseract-langpack-eng", "pacman": "tesseract-data-eng", "zypper": "tesseract-ocr-traineddata-eng", "apk": "tesseract-ocr-data-eng"},
    "libzbar": {"apt": "libzbar0", "dnf": "zbar", "pacman": "zbar", "zypper": "libzbar0", "apk": "zbar"},
    "ffmpeg": {"apt": "ffmpeg", "dnf": "ffmpeg", "pacman": "ffmpeg", "zypper": "ffmpeg", "apk": "ffmpeg"},
    "git": {"apt": "git", "dnf": "git", "pacman": "git", "zypper": "git", "apk": "git"},
    "curl": {"apt": "curl", "dnf": "curl", "pacman": "curl", "zypper": "curl", "apk": "curl"},
    "jq": {"apt": "jq", "dnf": "jq", "pacman": "jq", "zypper": "jq", "apk": "jq"},
}
MANAGERS = (
    ("apt-get", ["apt-get", "install", "-y"]),
    ("dnf", ["dnf", "install", "-y"]),
    ("pacman", ["pacman", "-S", "--noconfirm", "--needed"]),
    ("zypper", ["zypper", "--non-interactive", "install", "--no-recommends"]),
    ("apk", ["apk", "add", "--no-cache"]),
    ("brew", ["brew", "install"]),
)


def _installed():
    return {d.metadata.get("Name", "").lower().replace("_", "-") for d in importlib.metadata.distributions()}


def _package_manager():
    for name, prefix in MANAGERS:
        executable = shutil.which(name)
        if executable:
            return name, executable, prefix[1:]
    return None, None, None


def _system_packages(manifest, tool_id):
    declared = (manifest.get("dependencies") or {}).get("system") or []
    requested = list(dict.fromkeys([str(x).strip().lower() for x in declared if str(x).strip()] + SYSTEM.get(tool_id, [])))
    manager, _, _ = _package_manager()
    if not manager:
        return requested
    package_manager_key = "apt" if manager == "apt-get" else manager
    return [PACKAGE_NAMES.get(name, {}).get(package_manager_key, name) for name in requested]



def _inspect_project_requirements():
    """Check active PEP 508 requirements from the root requirements.txt."""
    requirements_file = ROOT / "requirements.txt"
    missing = []
    errors = []
    try:
        from packaging.requirements import Requirement
        from packaging.utils import canonicalize_name
    except Exception:
        # Keep the installer self-healing even before the optional parser
        # dependency itself has been installed.
        Requirement = None
        canonicalize_name = lambda value: re.sub(r"[-_.]+", "-", value).lower()
        missing.append("packaging>=23.0")

    if not requirements_file.is_file():
        return {
            "id": "osint-panel-core",
            "name": "Основное окружение OSINT Panel",
            "status": "missing",
            "missing_packages": [],
            "missing_binaries": [],
            "missing_system_packages": [],
            "package_manager": None,
            "message": "В корне проекта отсутствует requirements.txt.",
        }

    for raw_line in requirements_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(("-e ", "--", "-r ")):
            continue
        try:
            if Requirement is not None:
                requirement = Requirement(line)
                if requirement.marker and not requirement.marker.evaluate():
                    continue
                package_name = requirement.name
                specifier = requirement.specifier
            else:
                match = re.match(r"^([A-Za-z0-9_.-]+)", line)
                if not match:
                    errors.append(f"{line}: не удалось разобрать имя пакета")
                    continue
                package_name = match.group(1)
                specifier = None
            installed_version = importlib.metadata.version(canonicalize_name(package_name))
            if specifier and not specifier.contains(installed_version, prereleases=True):
                missing.append(line)
        except importlib.metadata.PackageNotFoundError:
            missing.append(line)
        except Exception as exc:
            errors.append(f"{line}: {str(exc)[:120]}")

    missing_binaries = []
    missing_system_packages = []
    manager, _, _ = _package_manager()
    tesseract = shutil.which("tesseract")
    if not tesseract:
        missing_binaries.append("tesseract")
    else:
        try:
            proc = subprocess.run([tesseract, "--list-langs"], capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=8)
            # Parse language identifiers from every output line. Do not assume
            # that the first line is always the heading: wrappers and distro
            # builds may prepend diagnostic lines.
            available_languages = {
                match.group(1).lower()
                for line in (proc.stdout or "").splitlines()
                if (match := re.match(r"^\s*([a-zA-Z0-9_]+)\s*$", line))
            }
            for language in ("rus", "eng"):
                if language not in available_languages:
                    missing_binaries.append("tesseract-lang-" + language)
        except Exception:
            missing_binaries.extend(["tesseract-lang-rus", "tesseract-lang-eng"])
    if missing_binaries:
        manager_key = "apt" if manager == "apt-get" else manager
        missing_system_packages = [
            PACKAGE_NAMES.get(name, {}).get(manager_key, name)
            for name in missing_binaries
        ]
    row = {
        "id": "osint-panel-core",
        "name": "Основное окружение OSINT Panel",
        "status": "missing" if missing or errors or missing_binaries else "ready",
        "missing_packages": missing,
        "missing_binaries": missing_binaries,
        "missing_system_packages": missing_system_packages,
        "package_manager": manager,
    }
    if errors:
        row["message"] = "Не удалось проверить часть требований: " + "; ".join(errors[:5])
    return row



def inspect_public_tunnel():
    binary = shutil.which("cloudflared")
    return {
        "id": "cloudflared",
        "name": "Cloudflare Tunnel — публичная ссылка",
        "status": "ready" if binary else "missing",
        "binary": binary,
        "message": "Готов к запуску публичного туннеля." if binary else "Не установлен. Для Kali/Debian установка выполняется через официальный репозиторий Cloudflare.",
    }


def install_public_tunnel(admin_password=None):
    """Install cloudflared; sudo credentials are supplied transiently by the local UI."""
    existing = inspect_public_tunnel()
    if existing["status"] == "ready":
        return {**existing, "success": True, "action": "none"}
    if sys.platform == "darwin" and shutil.which("brew"):
        try:
            proc = subprocess.run(["brew", "install", "cloudflared"], capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=900)
            if proc.returncode == 0 and shutil.which("cloudflared"):
                return {**inspect_public_tunnel(), "success": True, "action": "installed",
                        "message": "Cloudflare Tunnel установлен через Homebrew."}
            return {**inspect_public_tunnel(), "success": False, "action": "failed",
                    "error": (proc.stderr or proc.stdout or "").strip()[-1800:] or "Homebrew не смог установить cloudflared."}
        except Exception as exc:
            return {**inspect_public_tunnel(), "success": False, "action": "failed", "error": str(exc)[:1200]}
    if not sys.platform.startswith("linux") or not shutil.which("apt-get"):
        return {**existing, "success": False, "action": "unsupported",
                "error": "Автоустановка поддерживается для Kali/Debian/Ubuntu и macOS с Homebrew."}
    script = (
        "set -eu\ncommand -v curl >/dev/null\ncommand -v gpg >/dev/null\n"
        "install -d -m 0755 /usr/share/keyrings\n"
        "curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | gpg --dearmor --yes -o /usr/share/keyrings/cloudflare-main.gpg\n"
        "chmod 0644 /usr/share/keyrings/cloudflare-main.gpg\n"
        "printf '%s\\n' 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' > /etc/apt/sources.list.d/cloudflared.list\n"
        "apt-get update\nDEBIAN_FRONTEND=noninteractive apt-get install -y cloudflared\n"
    )
    try:
        env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            command, input_data = ["/bin/sh", "-c", script], None
        else:
            sudo = shutil.which("sudo")
            if not sudo:
                return {**existing, "success": False, "action": "failed",
                        "error": "Команда sudo не найдена. Установите sudo или запустите панель от администратора."}
            if not isinstance(admin_password, str) or not admin_password:
                return {**existing, "success": False, "action": "auth-required",
                        "error": "Введите пароль администратора Linux в окне OSINT Panel."}
            command, input_data = [sudo, "-S", "-p", "", "/bin/sh", "-c", script], admin_password + "\n"
        proc = subprocess.run(command, cwd=str(ROOT), input=input_data, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=900, env=env)
        if proc.returncode == 0 and shutil.which("cloudflared"):
            return {**inspect_public_tunnel(), "success": True, "action": "installed",
                    "message": "Cloudflare Tunnel установлен из официального репозитория."}
        detail = (proc.stderr or proc.stdout or "").strip()[-2200:]
        if "incorrect password" in detail.lower() or "a password is required" in detail.lower():
            detail = "Неверный пароль sudo. Проверьте пароль и повторите установку."
        return {**inspect_public_tunnel(), "success": False, "action": "failed",
                "error": detail or "Установка завершилась с ошибкой. Проверьте наличие curl и gpg."}
    except subprocess.TimeoutExpired:
        return {**inspect_public_tunnel(), "success": False, "action": "failed", "error": "Установка cloudflared превысила 15 минут."}
    except Exception as exc:
        return {**inspect_public_tunnel(), "success": False, "action": "failed", "error": str(exc)[:1800]}

def inspect_tools():
    installed = _installed()
    rows = []
    for path in sorted((ROOT / "tools").glob("*/manifest.json")):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if manifest.get("enabled") is False or manifest.get("status") not in {"integrated", "legacy"}:
            continue
        entrypoints = manifest.get("entrypoints") or {}
        # Frontend-only workspaces can still own runtime dependencies.
        if not entrypoints.get("backend_adapter") and not entrypoints.get("page_url"):
            continue
        tool_id = path.parent.name
        deps = manifest.get("dependencies") or {}
        packages = list(dict.fromkeys([str(x) for x in (deps.get("python") or []) + EXTRA.get(tool_id, [])]))
        missing = [p for p in packages if p.lower().replace("_", "-") not in installed]
        declared_system = list(dict.fromkeys([str(x).strip().lower() for x in (deps.get("system") or []) if str(x).strip()] + SYSTEM.get(tool_id, [])))
        missing_bins = []
        for binary in declared_system:
            available = bool(ctypes.util.find_library("zbar")) if binary == "libzbar" else bool(shutil.which(binary))
            if binary == "gau" and not available:
                available = bool(shutil.which("getallurls"))
            if not available:
                missing_bins.append(binary)
        manager, _, _ = _package_manager()
        package_names = _system_packages(manifest, tool_id)
        rows.append({
            "id": tool_id,
            "name": manifest.get("name", tool_id),
            "status": "missing" if missing or missing_bins else "ready",
            "missing_packages": missing,
            "missing_binaries": missing_bins,
            "missing_system_packages": package_names if missing_bins else [],
            "package_manager": manager,
        })
    rows.insert(0, _inspect_project_requirements())
    return rows


def _run_system_install(packages, timeout=1200, admin_password=None):
    manager, executable, suffix = _package_manager()
    if not manager:
        return False, "Не найден поддерживаемый пакетный менеджер ОС."
    safe_packages = [p for p in packages if re.fullmatch(r"[A-Za-z0-9+_.:-]+", p)]
    if not safe_packages:
        return False, "Нет безопасно распознанных системных пакетов."
    # Refresh Debian/Kali package indexes before installing language packs.
    # This avoids a false installation failure when the local apt cache is stale.
    if manager == "apt-get":
        command = ["/bin/sh", "-c",
            "apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y " + " ".join(safe_packages)]
    else:
        command = [executable, *suffix, *safe_packages]
    env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
    if manager == "brew":
        attempt, input_data = command, None
    elif hasattr(os, "geteuid") and os.geteuid() == 0:
        attempt, input_data = command, None
    else:
        sudo = shutil.which("sudo")
        if not sudo:
            return False, "Команда sudo не найдена. Установите sudo или запустите панель с правами администратора."
        if not isinstance(admin_password, str) or not admin_password:
            return False, "Для установки системных пакетов откройте встроенное окно и введите пароль Linux (sudo)."
        attempt, input_data = [sudo, "-S", "-p", "", *command], admin_password + "\n"
    try:
        proc = subprocess.run(attempt, cwd=str(ROOT), input=input_data, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        output = (proc.stderr or proc.stdout or "").strip()[-3500:]
        if proc.returncode == 0:
            return True, "Системные пакеты установлены: " + ", ".join(safe_packages)
        if "incorrect password" in output.lower() or "sorry, try again" in output.lower():
            return False, "Неверный пароль sudo. Проверьте пароль и повторите установку."
        return False, output or "Пакетный менеджер завершился с ошибкой."
    except subprocess.TimeoutExpired:
        return False, "Установка системных пакетов превысила 20 минут."
    except Exception as exc:
        return False, str(exc)[:1800]


def install_missing_tools(admin_password=None, progress=None):
    def report(percent, stage):
        if callable(progress):
            try:
                progress(percent, stage)
            except Exception:
                pass
    report(3, "Проверяем текущие зависимости")
    initial = inspect_tools()
    # Install all missing OS packages in one privileged transaction so the
    # desktop authentication dialog appears only once per user action.
    all_system_packages = sorted({p for row in initial for p in row.get("missing_system_packages", [])})
    system_install_ok, system_install_message = (True, "")
    if all_system_packages:
        report(12, "Устанавливаем системные пакеты: " + ", ".join(all_system_packages))
        system_install_ok, system_install_message = _run_system_install(all_system_packages, admin_password=admin_password)
        report(48, "Системные пакеты: " + ("готово" if system_install_ok else "ошибка установки"))
    else:
        report(15, "Системные пакеты уже установлены")
    results = []
    total_rows = max(1, len(initial))
    for row_index, row in enumerate(initial):
        report(50 + int(38 * row_index / total_rows), "Проверяем и устанавливаем: " + row.get("name", row.get("id", "инструмент")))
        messages = []
        action = "none"
        if row["missing_packages"]:
            if row["id"] == "blackbird":
                req = ROOT / "tools" / "blackbird" / "requirements.txt"
                command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(req)]
                cwd = str(req.parent)
            else:
                command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *row["missing_packages"]]
                cwd = str(ROOT)
            try:
                proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=900)
                output = (proc.stderr or proc.stdout or "").strip()[-1800:]
                if proc.returncode == 0:
                    action = "installed"
                    messages.append("Python-зависимости установлены.")
                else:
                    action = "failed"
                    messages.append(output or "pip завершился с ошибкой.")
            except subprocess.TimeoutExpired:
                action = "failed"
                messages.append("Установка Python-зависимостей превысила 15 минут.")
            except Exception as exc:
                action = "failed"
                messages.append(str(exc)[:1800])

        if row.get("missing_system_packages"):
            messages.append(system_install_message)
            if not system_install_ok:
                action = "failed"
            elif action == "none":
                action = "installed"

        results.append({**row, "action": action, "message": " ".join(messages) or "Зависимости уже установлены."})

    report(91, "Повторно проверяем все зависимости")
    final = {r["id"]: r for r in inspect_tools()}
    for row in results:
        current = final.get(row["id"])
        if current:
            row.update({k: current[k] for k in ("status", "missing_packages", "missing_binaries", "missing_system_packages", "package_manager")})
            if current["status"] == "ready" and row["action"] != "failed":
                row["message"] = (row.get("message", "") + " Проверка после установки пройдена.").strip()
    report(100, "Установка и контрольная проверка завершены")
    return results
