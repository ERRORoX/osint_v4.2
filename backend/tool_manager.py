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
}
PACKAGE_NAMES = {
    "whois": {"apt": "whois", "dnf": "whois", "pacman": "whois", "zypper": "whois", "apk": "whois"},
    "subfinder": {"apt": "subfinder", "dnf": "subfinder", "pacman": "subfinder", "zypper": "subfinder", "apk": "subfinder"},
    "dnsx": {"apt": "dnsx", "dnf": "dnsx", "pacman": "dnsx", "zypper": "dnsx", "apk": "dnsx"},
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
            available_languages = set((proc.stdout or "").splitlines()[1:])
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


def install_public_tunnel():
    """Install cloudflared from Cloudflare's official apt repository or Homebrew."""
    existing = inspect_public_tunnel()
    if existing["status"] == "ready":
        return {**existing, "success": True, "action": "none"}

    if sys.platform == "darwin" and shutil.which("brew"):
        try:
            proc = subprocess.run(
                ["brew", "install", "cloudflared"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=900,
            )
            if proc.returncode == 0 and shutil.which("cloudflared"):
                return {**inspect_public_tunnel(), "success": True, "action": "installed",
                        "message": "Cloudflare Tunnel установлен через Homebrew."}
            detail = (proc.stderr or proc.stdout or "").strip()[-1800:]
            return {**inspect_public_tunnel(), "success": False, "action": "failed",
                    "error": detail or "Homebrew не смог установить cloudflared."}
        except Exception as exc:
            return {**inspect_public_tunnel(), "success": False, "action": "failed", "error": str(exc)[:1200]}

    if not sys.platform.startswith("linux") or not shutil.which("apt-get"):
        return {**existing, "success": False, "action": "unsupported",
                "error": "Автоматическая установка через настройки сейчас поддерживается для Kali/Debian/Ubuntu и macOS с Homebrew."}

    script = (
        "set -eu\n"
        "command -v curl >/dev/null\n"
        "command -v gpg >/dev/null\n"
        "install -d -m 0755 /usr/share/keyrings\n"
        "curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg "
        "| gpg --dearmor --yes -o /usr/share/keyrings/cloudflare-main.gpg\n"
        "chmod 0644 /usr/share/keyrings/cloudflare-main.gpg\n"
        "printf '%s\\n' 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' "
        "> /etc/apt/sources.list.d/cloudflared.list\n"
        "apt-get update\n"
        "DEBIAN_FRONTEND=noninteractive apt-get install -y cloudflared\n"
    )
    try:
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            command = ["/bin/sh", "-c", script]
        else:
            pkexec = shutil.which("pkexec")
            sudo = shutil.which("sudo")
            command = [pkexec, "/bin/sh", "-c", script] if pkexec else None
            env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
            proc = None
            if command:
                try:
                    proc = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True,
                        encoding="utf-8", errors="replace", timeout=900, env=env)
                except Exception as exc:
                    proc = subprocess.CompletedProcess(command, 1, "", str(exc))
            # Some Kali sessions have no Polkit authentication agent. In that
            # case, ask for sudo credentials in a real desktop terminal, then
            # run the installer non-interactively from this process.
            if (proc is None or proc.returncode != 0) and sudo:
                terminal = shutil.which("konsole") or shutil.which("x-terminal-emulator") or shutil.which("xterm")
                if terminal:
                    if terminal.endswith("konsole"):
                        auth_command = [terminal, "--nofork", "-e", "sudo", "-v"]
                    elif terminal.endswith("xterm"):
                        auth_command = [terminal, "-e", "sudo", "-v"]
                    else:
                        auth_command = [terminal, "-e", "sudo", "-v"]
                    try:
                        auth = subprocess.run(auth_command, cwd=str(ROOT), timeout=300, env=os.environ.copy())
                        if auth.returncode == 0:
                            proc = subprocess.run([sudo, "-n", "/bin/sh", "-c", script],
                                cwd=str(ROOT), capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=900, env=env)
                        else:
                            detail = "Авторизация sudo отменена или завершилась с ошибкой."
                    except subprocess.TimeoutExpired:
                        detail = "Ожидание ввода пароля sudo превысило 5 минут."
                    except Exception as exc:
                        detail = str(exc)[:1200]
                else:
                    detail = "Polkit недоступен, а графический терминал для запроса пароля sudo не найден."
            if proc is None:
                return {**inspect_public_tunnel(), "success": False, "action": "failed",
                        "error": locals().get("detail", "Не удалось запустить установщик.")}
        if proc.returncode == 0 and shutil.which("cloudflared"):
            return {**inspect_public_tunnel(), "success": True, "action": "installed",
                    "message": "Cloudflare Tunnel установлен из официального репозитория."}
        detail = (proc.stderr or proc.stdout or "").strip()[-2500:] or locals().get("detail", "")
        return {**inspect_public_tunnel(), "success": False, "action": "failed",
                "error": detail or "Установка cloudflared завершилась с ошибкой. Проверьте системные зависимости curl и gpg."}
    except subprocess.TimeoutExpired:
        return {**inspect_public_tunnel(), "success": False, "action": "failed",
                "error": "Установка cloudflared превысила 15 минут."}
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


def _run_system_install(packages, timeout=1200):
    manager, executable, suffix = _package_manager()
    if not manager:
        return False, "Не найден поддерживаемый пакетный менеджер ОС."
    safe_packages = [p for p in packages if re.fullmatch(r"[A-Za-z0-9+_.:-]+", p)]
    if not safe_packages:
        return False, "Нет безопасно распознанных системных пакетов."
    command = [executable, *suffix, *safe_packages]
    if manager == "brew":
        # Homebrew normally installs into the current user's prefix; never use sudo.
        attempts = [("brew", command)]
    elif hasattr(os, "geteuid") and os.geteuid() == 0:
        attempts = [("root", command)]
    else:
        attempts = []
        # Prefer desktop Polkit so KDE/GNOME can display a native
        # administrator-authentication dialog.
        pkexec = shutil.which("pkexec")
        sudo = shutil.which("sudo")
        if pkexec:
            attempts.append(("pkexec", [pkexec, *command]))
        if sudo:
            attempts.append(("sudo", [sudo, "-n", *command]))
        if not attempts:
            return False, "Не найден pkexec или sudo. Для системной установки нужны права администратора."
    last_output = ""
    for auth_method, attempt in attempts:
        try:
            # Keep the desktop session environment so the Polkit agent can
            # display its native confirmation dialog.
            child_env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
            proc = subprocess.run(attempt, cwd=str(ROOT), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=timeout, env=child_env)
            last_output = (proc.stderr or proc.stdout or "").strip()[-3500:]
            if proc.returncode == 0:
                return True, "Установлено через " + manager + " с подтверждением " + auth_method + ": " + ", ".join(safe_packages)
            auth_error = any(s in last_output.lower() for s in ("a password is required", "authentication is required", "not authorized", "authorization required", "no authentication agent"))
            if auth_method == "pkexec" and auth_error and sudo:
                continue
            if not auth_error:
                break
        except subprocess.TimeoutExpired:
            return False, "Установка системных пакетов превысила 20 минут."
        except Exception as exc:
            last_output = str(exc)
    return False, last_output or "Пакетный менеджер завершился с ошибкой."


def install_missing_tools():
    initial = inspect_tools()
    # Install all missing OS packages in one privileged transaction so the
    # desktop authentication dialog appears only once per user action.
    all_system_packages = sorted({p for row in initial for p in row.get("missing_system_packages", [])})
    system_install_ok, system_install_message = (True, "")
    if all_system_packages:
        system_install_ok, system_install_message = _run_system_install(all_system_packages)
    results = []
    for row in initial:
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

    final = {r["id"]: r for r in inspect_tools()}
    for row in results:
        current = final.get(row["id"])
        if current:
            row.update({k: current[k] for k in ("status", "missing_packages", "missing_binaries", "missing_system_packages", "package_manager")})
            if current["status"] == "ready" and row["action"] != "failed":
                row["message"] = (row.get("message", "") + " Проверка после установки пройдена.").strip()
    return results
