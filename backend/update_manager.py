"""Безопасное обновление OSINT Panel для Git-клонов и установок из ZIP."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import requests

ROOT = Path(__file__).resolve().parents[1]
OWNER = "ERRORoX"
REPOSITORY = "OSINT"
BRANCH = "feature/panel-4.2-osint-expansion"
REMOTE = "origin"
VERSION_FILE = ROOT / ".osint-update.json"
GITHUB_API = "https://api.github.com"
ARCHIVE_URL = "https://codeload.github.com/{}/{}/zip/refs/heads/{}"

# Эти данные принадлежат пользователю и никогда не заменяются архивом.
PRESERVED_NAMES = {".git", ".venv", "venv", "data", ".env", ".updates", "__pycache__"}
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache"}


class UpdateError(RuntimeError):
    """Понятная ошибка обновления, показываемая в интерфейсе."""


def _git(*args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-c", "http.version=HTTP/1.1", "-C", str(ROOT), *args],
            check=True, capture_output=True, text=True, timeout=180,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise UpdateError("Ошибка Git: {}".format(str(detail).strip())) from exc
    return result.stdout.strip()


def _latest_commit() -> str:
    """Получает SHA ветки через GitHub API, с резервным git ls-remote."""
    api_error = None
    try:
        response = requests.get(
            "{}/repos/{}/{}/commits/{}".format(GITHUB_API, OWNER, REPOSITORY, BRANCH),
            headers={"Accept": "application/vnd.github+json", "User-Agent": "OSINT-Panel-Updater"},
            timeout=(10, 20),
        )
        response.raise_for_status()
        sha = response.json().get("sha")
        if isinstance(sha, str) and len(sha) >= 12:
            return sha
        api_error = "GitHub API не вернул корректный SHA коммита"
    except (requests.RequestException, ValueError, KeyError) as exc:
        api_error = str(exc)

    # Резервный канал: git ls-remote не использует Python requests и иногда
    # работает в сетях, где TLS-соединение requests с api.github.com обрывается.
    repository_url = "https://github.com/{}/{}.git".format(OWNER, REPOSITORY)
    try:
        result = subprocess.run(
            ["git", "-c", "http.version=HTTP/1.1", "ls-remote", repository_url, "refs/heads/" + BRANCH],
            check=True, capture_output=True, text=True, timeout=35,
        )
        for line in result.stdout.splitlines():
            fields = line.strip().split()
            if len(fields) == 2 and fields[1] == "refs/heads/" + BRANCH:
                sha = fields[0]
                if len(sha) >= 12 and all(char in "0123456789abcdefABCDEF" for char in sha):
                    return sha
        raise ValueError("git ls-remote не вернул SHA нужной ветки")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError, ValueError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise UpdateError(
            "Не удалось связаться с GitHub ни через API, ни через git ls-remote. "
            "API: {}. Git: {}. Проверь HTTPS/SSL, прокси и доступ к github.com.".format(
                api_error, str(detail).strip()
            )
        ) from exc


def _saved_version() -> str:
    try:
        data = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        return str(data.get("commit") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def check_update() -> dict:
    # Для Git-клона не обращаемся к GitHub API и не используем отдельный
    # ls-remote: fetch обновляет origin/BRANCH, а SHA читаем локально.
    # Это убирает зависимость от api.github.com и работает через тот же
    # транспорт, которым пользователь клонировал репозиторий.
    if (ROOT / ".git").is_dir():
        try:
            _git("fetch", "--prune", "--quiet", REMOTE, BRANCH)
            current = _git("rev-parse", "HEAD")
            latest = _git("rev-parse", "{}/{}".format(REMOTE, BRANCH))
            behind = int(_git("rev-list", "--count", "HEAD..{}/{}".format(REMOTE, BRANCH)))
            branch = _git("branch", "--show-current")
            if not branch:
                raise UpdateError("Git-клон находится в состоянии detached HEAD. Переключись на ветку {}.".format(BRANCH))
            return {
                "current": current[:12], "latest": latest[:12],
                "available": behind > 0 or current != latest,
                "commits_behind": behind, "branch": BRANCH,
                "current_branch": branch, "channel": "development",
                "stable_releases": False, "installation_type": "git",
            }
        except UpdateError:
            # Если Git-клон не может обновить origin, не маскируем сетевую ошибку.
            raise

    # Для ZIP-установки оставляем API + git ls-remote как источники SHA.
    latest = _latest_commit()
    current = _saved_version()
    behind = 0
    if current and current != latest:
        # ZIP-установка не имеет git history: считаем коммиты через GitHub Compare API.
        try:
            comparison = requests.get(
                "{}/repos/{}/{}/compare/{}...{}".format(GITHUB_API, OWNER, REPOSITORY, current, latest),
                headers={"Accept": "application/vnd.github+json", "User-Agent": "OSINT-Panel-Updater"},
                timeout=20,
            )
            comparison.raise_for_status()
            payload = comparison.json()
            if payload.get("status") == "ahead":
                behind = int(payload.get("ahead_by") or 0)
            elif payload.get("status") == "identical":
                behind = 0
            elif payload.get("status") == "behind":
                behind = 0
            else:
                behind = max(1, int(payload.get("ahead_by") or 0))
        except (requests.RequestException, ValueError, TypeError):
            behind = 1
    return {
        "current": current[:12] if current else "не определена",
        "latest": latest[:12], "available": not current or current != latest,
        "commits_behind": behind, "branch": BRANCH,
        "current_branch": None, "channel": "development",
        "stable_releases": False, "installation_type": "zip",
    }


def _is_preserved(relative: Path) -> bool:
    return any(part in PRESERVED_NAMES or part in SKIP_PARTS for part in relative.parts)


def _create_backup(stamp: str) -> Path:
    backup_root = ROOT / ".updates" / ("backup-" + stamp)
    backup_root.mkdir(parents=True, exist_ok=False)
    for source in ROOT.iterdir():
        if source.name in PRESERVED_NAMES or source.name in SKIP_PARTS:
            continue
        destination = backup_root / source.name
        if source.is_dir():
            shutil.copytree(source, destination, ignore=shutil.ignore_patterns(
                "__pycache__", ".pytest_cache", ".mypy_cache", "*.pyc"
            ))
        elif source.is_file():
            shutil.copy2(source, destination)
    return backup_root


def _install_archive(latest: str, report: Callable[[int, str], None]) -> Path:
    report(28, "Загрузка архива с GitHub")
    try:
        response = requests.get(
            ARCHIVE_URL.format(OWNER, REPOSITORY, BRANCH),
            headers={"User-Agent": "OSINT-Panel-Updater"},
            timeout=(20, 180), stream=True,
        )
        response.raise_for_status()
        with tempfile.TemporaryDirectory(prefix="osint-update-") as temp_name:
            temp = Path(temp_name)
            archive = temp / "source.zip"
            with archive.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        output.write(chunk)
            if not zipfile.is_zipfile(archive):
                raise UpdateError("GitHub вернул некорректный ZIP-архив.")
            extract = temp / "extract"
            extract.mkdir()
            with zipfile.ZipFile(archive) as zf:
                members = zf.infolist()
                for member in members:
                    path = Path(member.filename)
                    if path.is_absolute() or ".." in path.parts:
                        raise UpdateError("Архив содержит небезопасный путь; обновление отменено.")
                zf.extractall(extract)
            roots = [p for p in extract.iterdir() if p.is_dir()]
            if len(roots) != 1:
                raise UpdateError("Не удалось определить корневую папку архива.")
            source_root = roots[0]
            if not (source_root / "run.py").is_file() or not (source_root / "backend").is_dir():
                raise UpdateError("Архив не похож на корректную сборку OSINT Panel.")
            report(52, "Проверка файлов и сохранение настроек")
            # Сначала готовим список файлов; каталоги пользовательских данных пропускаются.
            files = []
            for source in source_root.rglob("*"):
                relative = source.relative_to(source_root)
                if _is_preserved(relative):
                    continue
                if source.is_file():
                    files.append((source, relative))
            report(65, "Установка файлов программы")
            for index, (source, relative) in enumerate(files):
                target = ROOT / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                if index % 100 == 0:
                    report(65 + int(15 * (index + 1) / max(1, len(files))), "Копирование файлов программы")
        VERSION_FILE.write_text(json.dumps({
            "commit": latest, "updated_at": datetime.now(timezone.utc).isoformat(),
            "branch": BRANCH, "method": "zip",
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return ROOT / ".updates"
    except UpdateError:
        raise
    except (requests.RequestException, OSError, zipfile.BadZipFile, shutil.Error) as exc:
        raise UpdateError("Не удалось установить ZIP-обновление: {}".format(exc)) from exc
    finally:
        try:
            response.close()
        except (NameError, AttributeError):
            pass


def _install_git(latest: str, report: Callable[[int, str], None]) -> dict:
    current_branch = _git("branch", "--show-current")
    if current_branch != BRANCH:
        raise UpdateError(
            "Обновление разрешено только из ветки {}. Текущая ветка: {}.".format(
                BRANCH, current_branch or "detached HEAD"
            )
        )
    stash_ref = None
    if _git("status", "--porcelain"):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        _git("stash", "push", "--include-untracked", "-m", "OSINT Panel auto-update " + stamp)
        stash_ref = _git("rev-parse", "stash@{0}")
    try:
        _git("fetch", "--quiet", REMOTE, BRANCH)
        current = _git("rev-parse", "HEAD")
        if current == latest:
            return {"updated": False, "message": "Установлена последняя версия."}
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        backup_branch = "backup/before-update-" + stamp
        _git("branch", backup_branch, "HEAD")
        _git("merge", "--ff-only", "{}/{}".format(REMOTE, BRANCH))
        return {"updated": True, "backup_branch": backup_branch}
    except UpdateError:
        raise
    finally:
        if stash_ref:
            try:
                entries = _git("stash", "list", "--format=%gd %H").splitlines()
                ref = next((line.split()[0] for line in entries if len(line.split()) == 2 and line.split()[1] == stash_ref), None)
                if ref:
                    _git("stash", "apply", "--index", stash_ref)
                    _git("stash", "drop", ref)
            except UpdateError as exc:
                raise UpdateError("Локальные изменения сохранены в Git stash, но не восстановлены автоматически: {}".format(exc)) from exc


def install_update(progress: Callable[[int, str], None] | None = None) -> dict:
    def report(percent: int, stage: str) -> None:
        if progress:
            progress(max(0, min(100, int(percent))), stage)

    report(3, "Проверка доступного обновления")
    check = check_update()
    if not check["available"]:
        report(100, "Установлена последняя версия")
        return {"updated": False, "message": "Установлена последняя версия.", **check}

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    report(15, "Создание резервной копии")
    backup = _create_backup(stamp)
    if check.get("installation_type") == "git":
        report(25, "Обновление Git-клона")
        result = _install_git(check["latest"], report)
    else:
        _install_archive(check["latest"], report)
        result = {"updated": True, "backup_path": str(backup), "installation_type": "zip"}

    try:
        report(85, "Установка Python-зависимостей")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
            check=True, capture_output=True, text=True, timeout=600,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise UpdateError(
            "Файлы обновлены, но установка зависимостей завершилась ошибкой. "
            "Резервная копия находится в {}. Ошибка: {}".format(backup, str(detail).strip())
        ) from exc

    if check.get("installation_type") == "git":
        VERSION_FILE.write_text(json.dumps({
            "commit": check["latest"], "updated_at": datetime.now(timezone.utc).isoformat(),
            "branch": BRANCH, "method": "git",
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    report(98, "Проверка установленной версии")
    after = check_update()
    report(100, "Обновление завершено")
    return {
        **result, "updated": bool(result.get("updated")),
        "message": "Обновление установлено. Настройки, база данных и виртуальное окружение сохранены. Сервер будет перезапущен.",
        "restart_required": bool(result.get("updated")), **after,
    }
