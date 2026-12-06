"""Безопасное и ускоренное обновление OSINT Panel для Git-клонов и ZIP-установок."""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from db.sync import (
    create_device_snapshot,
    merge_repository_snapshots,
    sync_from_repository,
    create_device_media_snapshot,
    merge_repository_media_snapshots,
)

import requests

ROOT = Path(__file__).resolve().parents[1]
OWNER = "ERRORoX"
REPOSITORY = "osint_v4.2"
BRANCH = "feature/panel-4.2-osint-expansion"
REMOTE = "origin"
VERSION_FILE = ROOT / ".osint-update.json"
GITHUB_API = "https://api.github.com"
ARCHIVE_URL = "https://codeload.github.com/{}/{}/zip/refs/heads/{}"

PRESERVED_NAMES = {".git", ".venv", "venv", "data", ".env", ".updates", "__pycache__"}
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache"}


class UpdateError(RuntimeError):
    """Понятная ошибка обновления, показываемая в интерфейсе."""


def _git_index_path() -> Path:
    git_dir = ROOT / ".git"
    if git_dir.is_dir():
        return git_dir / "index"
    if git_dir.is_file():
        try:
            marker = git_dir.read_text(encoding="utf-8").strip()
            if marker.startswith("gitdir:"):
                target = Path(marker.split(":", 1)[1].strip())
                return (ROOT / target).resolve() / "index" if not target.is_absolute() else target / "index"
        except OSError:
            pass
    return git_dir / "index"


def _active_git_processes() -> list[str] | None:
    """Return matching Git processes; None means the process table is unavailable."""
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return None
    active = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit() or int(entry.name) == __import__("os").getpid():
            continue
        try:
            command = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
            cwd = (entry / "cwd").resolve()
            if "git" in command.lower() and (cwd == ROOT or str(ROOT) in command):
                active.append("{}: {}".format(entry.name, command[:180]))
        except (OSError, PermissionError):
            continue
    return active


def _untrack_runtime_artifacts() -> list[str]:
    """Remove local databases and build caches from Git's index without deleting files."""
    tracked = _git("ls-files", "-z").split("\0")
    runtime_paths = []
    for raw_path in tracked:
        if not raw_path:
            continue
        path = Path(raw_path)
        parts = {part.lower() for part in path.parts}
        suffix = path.suffix.lower()
        is_database = suffix in {".db", ".sqlite", ".sqlite3"} or path.name.lower().endswith(
            (".db-wal", ".db-shm", ".db-journal", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal")
        )
        is_build_cache = ".gradle" in parts or "__pycache__" in parts or ".pytest_cache" in parts
        if is_database or is_build_cache:
            runtime_paths.append(raw_path)
    if runtime_paths:
        _git("rm", "--cached", "--ignore-unmatch", "--", *runtime_paths)
    return runtime_paths


def _prepare_git_index() -> None:
    """Safely recover a stale index.lock without touching an active Git operation."""
    index = _git_index_path()
    lock = index.with_name(index.name + ".lock")
    if not lock.exists():
        return
    active = _active_git_processes()
    if active is None or active:
        detail = " ".join(active or [])
        raise UpdateError(
            "Git-индекс сейчас заблокирован файлом index.lock. "
            "Обнаружена активная или непроверяемая Git-операция{}; дождитесь её завершения "
            "и повторите действие. Файл блокировки не удалён.".format(": " + detail if detail else "")
        )
    try:
        lock.unlink()
    except OSError as exc:
        raise UpdateError(
            "Не удалось убрать устаревшую блокировку Git-индекса: {}. "
            "Проверь права доступа к папке .git и свободное место на диске.".format(exc)
        ) from exc


def _git(*args: str, timeout: int = 180) -> str:
    try:
        result = subprocess.run(
            ["git", "-c", "http.version=HTTP/1.1", "-c", "http.lowSpeedLimit=0", "-C", str(ROOT), *args],
            check=True, capture_output=True, text=True, timeout=timeout,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        message = str(detail).strip()
        lowered = message.lower()
        if "index" in lowered and any(term in lowered for term in ("write", "lock", "permission", "unable")):
            message += (
                "\nПроблема записи Git-индекса. Проверьте свободное место и права на папку .git; "
                "если существует .git/index.lock, не удаляйте его при работающем Git."
            )
        raise UpdateError("Ошибка Git: {}".format(message)) from exc
    return result.stdout.strip()


def _resolve_unmerged(preference: str) -> list[str]:
    """Resolve remaining Git paths deterministically after a merge/stash.

    'ours' keeps this device's version; 'theirs' keeps the incoming version.
    The pre-operation branch/stash remains available as a recovery point.
    """
    if preference not in {"ours", "theirs"}:
        raise ValueError("Неверная стратегия разрешения конфликтов.")
    raw = _git("diff", "--name-only", "--diff-filter=U")
    paths = [line for line in raw.splitlines() if line]
    for path in paths:
        _git("checkout", "--" + preference, "--", path)
        _git("add", "--", path)
    return paths


def _latest_commit() -> str:
    api_error = None
    try:
        response = requests.get(
            "{}/repos/{}/{}/commits/{}".format(GITHUB_API, OWNER, REPOSITORY, BRANCH),
            headers={"Accept": "application/vnd.github+json", "User-Agent": "OSINT-Panel-Updater"},
            timeout=(3, 5),
        )
        response.raise_for_status()
        sha = response.json().get("sha")
        if isinstance(sha, str) and len(sha) >= 12:
            return sha
        api_error = "GitHub API не вернул корректный SHA коммита"
    except (requests.RequestException, ValueError, KeyError) as exc:
        api_error = str(exc)

    repository_url = "https://github.com/{}/{}.git".format(OWNER, REPOSITORY)
    try:
        result = subprocess.run(
            ["git", "-c", "http.version=HTTP/1.1", "ls-remote", repository_url, "refs/heads/" + BRANCH],
            check=True, capture_output=True, text=True, timeout=8,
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


def _load_version() -> dict:
    try:
        data = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _saved_version() -> str:
    return str(_load_version().get("commit") or "")


def _requirements_hash() -> str:
    requirements = ROOT / "requirements.txt"
    if not requirements.is_file():
        return ""
    return hashlib.sha256(requirements.read_bytes()).hexdigest()


def _write_version(commit: str, method: str) -> str:
    digest = _requirements_hash()
    VERSION_FILE.write_text(json.dumps({
        "commit": commit,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "branch": BRANCH,
        "method": method,
        "requirements_sha256": digest,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return digest


def _needs_dependency_install(previous_hash: str, current_hash: str, requirements_changed: bool = False) -> bool:
    # Старые установки без отпечатка зависимостей один раз проходят полную синхронизацию.
    return requirements_changed or not previous_hash or previous_hash != current_hash


def check_update() -> dict:
    if (ROOT / ".git").is_dir():
        # Проверка не должна выполнять git fetch: он загружает refs/объекты
        # и может долго ждать сеть. Сравниваем локальный HEAD с GitHub API.
        current = _git("rev-parse", "HEAD")
        branch = _git("branch", "--show-current")
        if not branch:
            raise UpdateError("Git-клон находится в состоянии detached HEAD. Переключись на ветку {}.".format(BRANCH))

        latest = ""
        behind = 0
        compare_status = ""
        try:
            comparison = requests.get(
                "{}/repos/{}/{}/compare/{}...{}".format(
                    GITHUB_API, OWNER, REPOSITORY, current, BRANCH
                ),
                headers={"Accept": "application/vnd.github+json", "User-Agent": "OSINT-Panel-Updater"},
                timeout=(3, 5),
            )
            comparison.raise_for_status()
            payload = comparison.json()
            compare_status = str(payload.get("status") or "")
            latest = str((payload.get("head_commit") or {}).get("sha") or "")
            if compare_status in ("ahead", "diverged"):
                behind = max(1, int(payload.get("ahead_by") or 0))
        except (requests.RequestException, ValueError, TypeError, KeyError):
            latest = ""

        if not latest or len(latest) < 12:
            # Резервный короткий запрос; сетевой git fetch не используется.
            latest = _latest_commit()
            behind = 1 if current != latest else 0

        available = (
            compare_status in ("ahead", "diverged")
            if compare_status else current != latest
        )
        if available and behind < 1:
            behind = 1
        return {
            "current": current[:12], "latest": latest[:12],
            "available": available,
            "commits_behind": behind, "branch": BRANCH,
            "current_branch": branch, "channel": "development",
            "stable_releases": False, "installation_type": "git",
        }

    latest = _latest_commit()
    current = _saved_version()
    behind = 0
    if current and current != latest:
        try:
            comparison = requests.get(
                "{}/repos/{}/{}/compare/{}...{}".format(GITHUB_API, OWNER, REPOSITORY, current, latest),
                headers={"Accept": "application/vnd.github+json", "User-Agent": "OSINT-Panel-Updater"},
                timeout=(3, 5),
            )
            comparison.raise_for_status()
            payload = comparison.json()
            if payload.get("status") == "ahead":
                behind = int(payload.get("ahead_by") or 0)
            elif payload.get("status") not in ("identical", "behind"):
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
    report(8, "Загрузка архива с GitHub")
    response = None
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
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        output.write(chunk)
            if not zipfile.is_zipfile(archive):
                raise UpdateError("GitHub вернул некорректный ZIP-архив.")
            extract = temp / "extract"
            extract.mkdir()
            with zipfile.ZipFile(archive) as zf:
                members = zf.infolist()
                for member in members:
                    member_path = Path(member.filename)
                    if member_path.is_absolute() or ".." in member_path.parts:
                        raise UpdateError("Архив содержит небезопасный путь; обновление отменено.")
                zf.extractall(extract)
            roots = [p for p in extract.iterdir() if p.is_dir()]
            if len(roots) != 1:
                raise UpdateError("Не удалось определить корневую папку архива.")
            source_root = roots[0]
            if not (source_root / "run.py").is_file() or not (source_root / "backend").is_dir():
                raise UpdateError("Архив не похож на корректную сборку OSINT Panel.")
            report(42, "Подготовка файлов обновления")
            files = []
            for source in source_root.rglob("*"):
                relative = source.relative_to(source_root)
                if not _is_preserved(relative) and source.is_file():
                    files.append((source, relative))
            report(48, "Установка файлов программы")
            total = max(1, len(files))
            for index, (source, relative) in enumerate(files, 1):
                target = ROOT / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                if index % 50 == 0 or index == total:
                    report(48 + int(34 * index / total), "Копирование файлов: {} из {}".format(index, total))
        return ROOT / ".updates"
    except UpdateError:
        raise
    except (requests.RequestException, OSError, zipfile.BadZipFile, shutil.Error) as exc:
        raise UpdateError("Не удалось установить ZIP-обновление: {}".format(exc)) from exc
    finally:
        if response is not None:
            response.close()


def _install_git(report: Callable[[int, str], None]) -> dict:
    _prepare_git_index()
    current_branch = _git("branch", "--show-current")
    if current_branch != BRANCH:
        raise UpdateError(
            "Обновление разрешено только из ветки {}. Текущая ветка: {}.".format(
                BRANCH, current_branch or "detached HEAD"
            )
        )

    # Detach every legacy tracked SQLite/runtime artifact before merging.
    # Files remain on disk; only their Git index entries are removed.
    _untrack_runtime_artifacts()

    stash_ref = None
    if _git("status", "--porcelain"):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        _git("stash", "push", "--include-untracked", "-m", "OSINT Panel auto-update " + stamp)
        stash_ref = _git("rev-parse", "stash@{0}")

    try:
        report(12, "Получение изменений Git")
        # Единственный fetch непосредственно в процессе установки.
        repository_url = "https://github.com/{}/{}.git".format(OWNER, REPOSITORY)
        remote_ref = "refs/remotes/{}/{}".format(REMOTE, BRANCH)
        _git(
            "fetch", "--prune", "--quiet", repository_url,
            "+refs/heads/{}:{}".format(BRANCH, remote_ref),
        )
        current = _git("rev-parse", "HEAD")
        latest = _git("rev-parse", remote_ref)
        if current == latest:
            return {"updated": False, "message": "Установлена последняя версия.", "latest": latest}

        changed_requirements = bool(_git("diff", "--name-only", current, latest, "--", "requirements.txt"))
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        backup_branch = "backup/before-update-" + stamp
        report(24, "Создание резервной ветки")
        _git("branch", backup_branch, "HEAD")
        report(34, "Применение обновления")
        # Incoming GitHub code wins only on overlapping hunks. Non-overlapping
        # work from both devices is merged automatically. DB/runtime files are
        # excluded from Git and are never resolved by this code path.
        try:
            _git("merge", "--no-edit", "-X", "theirs", remote_ref)
        except UpdateError as exc:
            unresolved = _resolve_unmerged("theirs")
            if unresolved:
                try:
                    _git("commit", "--no-edit")
                except UpdateError as commit_exc:
                    raise UpdateError(
                        "Не удалось автоматически завершить объединение. "
                        "Локальная резервная ветка: {}. Причина: {}".format(backup_branch, commit_exc)
                    ) from commit_exc
            else:
                raise UpdateError(
                    "Git не смог завершить обновление (это не конфликт строк кода). "
                    "Локальная резервная ветка: {}. Причина: {}".format(backup_branch, exc)
                ) from exc
        return {
            "updated": True, "backup_branch": backup_branch,
            "latest": latest, "requirements_changed": changed_requirements,
        }
    finally:
        if stash_ref:
            try:
                entries = _git("stash", "list", "--format=%gd %H").splitlines()
                ref = next((line.split()[0] for line in entries if len(line.split()) == 2 and line.split()[1] == stash_ref), None)
                if ref:
                    try:
                        _git("stash", "apply", "--index", stash_ref)
                    except UpdateError:
                        # Keep this device's uncommitted edits on overlapping paths;
                        # the incoming GitHub version remains recoverable in the backup branch.
                        _resolve_unmerged("theirs")
                        if _git("diff", "--cached", "--name-only") or _git("diff", "--name-only"):
                            _git("add", "--all")
                    _git("stash", "drop", ref)
            except UpdateError as exc:
                raise UpdateError("Локальные изменения сохранены в Git stash и резервной ветке, но автоматическое восстановление не завершилось: {}".format(exc)) from exc


def _install_dependencies(report: Callable[[int, str], None]) -> None:
    report(84, "Синхронизация Python-зависимостей")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
            check=True, capture_output=True, text=True, timeout=600,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise UpdateError(
            "Файлы обновлены, но установка зависимостей завершилась ошибкой. "
            "Резервная копия/ветка сохранена. Ошибка: {}".format(str(detail).strip())
        ) from exc



def publish_changes(progress: Callable[[int, str], None] | None = None) -> dict:
    """Publish source and a merged SQLite snapshot to the existing GitHub branch."""
    def report(percent: int, stage: str) -> None:
        if progress:
            progress(percent, stage)

    if not (ROOT / ".git").exists():
        raise UpdateError("Эта установка не является Git-клоном. Отправка доступна после клонирования репозитория.")
    _prepare_git_index()
    branch = _git("branch", "--show-current")
    if branch != BRANCH:
        raise UpdateError("Отправка разрешена только из ветки {}. Текущая ветка: {}.".format(BRANCH, branch or "detached HEAD"))

    database = ROOT / "data" / "osint_panel.db"
    if database.is_file():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        backup = ROOT / ".updates" / "database-backups" / ("osint_panel-" + stamp + ".db")
        backup.parent.mkdir(parents=True, exist_ok=True)
        try:
            with sqlite3.connect(str(database), timeout=30) as connection:
                checkpoint = connection.execute("PRAGMA wal_checkpoint(FULL)").fetchone()
                if checkpoint and int(checkpoint[0]) != 0:
                    raise UpdateError("База занята другой операцией. Повтори отправку через несколько секунд.")
                integrity = connection.execute("PRAGMA integrity_check").fetchone()
                if not integrity or integrity[0] != "ok":
                    raise UpdateError("Проверка целостности SQLite не пройдена. База не отправлена.")
            shutil.copy2(database, backup)
        except sqlite3.Error as exc:
            raise UpdateError("Не удалось безопасно подготовить SQLite: {}".format(exc)) from exc

    report(8, "Подготовка локальных изменений")
    _untrack_runtime_artifacts()
    _git("add", "--all")
    staged = _git("diff", "--cached", "--name-only")
    if staged:
        report(20, "Сохранение изменений программы")
        _git("-c", "user.name=OSINT Panel", "-c", "user.email=osint-panel@users.noreply.github.com",
             "commit", "-m", "Sync OSINT Panel source changes")

    report(35, "Получение данных с GitHub")
    remote_ref = "refs/remotes/{}/{}".format(REMOTE, BRANCH)
    repository_url = "https://github.com/{}/{}.git".format(OWNER, REPOSITORY)
    _git("fetch", "--quiet", repository_url,
         "+refs/heads/{}:{}".format(BRANCH, remote_ref))
    local = _git("rev-parse", "HEAD")
    remote = _git("rev-parse", remote_ref)
    backup_branch = None

    if local != remote:
        is_ancestor = subprocess.run(
            ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", remote, local],
            capture_output=True, text=True, timeout=30,
        )
        if is_ancestor.returncode != 0:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
            backup_branch = "backup/before-publish-" + stamp
            _git("branch", backup_branch, "HEAD")
            report(48, "Объединение изменений программы")
            try:
                # Keep this device's code on overlapping hunks; preserve all non-overlapping remote work.
                _git("merge", "--no-edit", "-X", "ours", remote_ref)
            except UpdateError as exc:
                unresolved = _resolve_unmerged("ours")
                if unresolved:
                    _git("commit", "--no-edit")
                else:
                    raise UpdateError(
                        "Не удалось объединить историю перед отправкой. "
                        "Локальная резервная ветка: {}. Причина: {}".format(backup_branch, exc)
                    ) from exc

    report(62, "Объединение записей базы данных")
    try:
        db_result = merge_repository_snapshots()
        media_result = merge_repository_media_snapshots()
        snapshot = create_device_snapshot()
        media_snapshot = create_device_media_snapshot()
    except Exception as exc:
        raise UpdateError(
            "Не удалось объединить базу и медиафайлы. Локальные файлы не удалены; причина: {}".format(exc)
        ) from exc

    if snapshot or media_snapshot:
        _git("add", "--", ".osint-sync")
    if _git("diff", "--cached", "--name-only"):
        _git("-c", "user.name=OSINT Panel", "-c", "user.email=osint-panel@users.noreply.github.com",
             "commit", "-m", "Sync OSINT Panel database and media snapshots")

    report(82, "Отправка объединённых изменений на GitHub")
    local = _git("rev-parse", "HEAD")
    remote = _git("rev-parse", remote_ref)
    if local != remote:
        _git("push", "--progress", REMOTE, "{}:refs/heads/{}".format(BRANCH, BRANCH), timeout=900)

    report(100, "Программа, база и медиафайлы отправлены на GitHub")
    return {
        "pushed": local != remote,
        "message": "Изменения программы, базы и медиафайлов синхронизированы с GitHub. "
                   "Добавлено записей: {}; восстановлено файлов: {}.".format(
                       db_result.get("inserted", 0), media_result.get("inserted", 0)
                   ),
        "current": local[:12],
        "database_included": bool(snapshot),
        "database_sync": db_result,
        "media_sync": media_result,
        "media_included": bool(media_snapshot),
        "backup_branch": backup_branch,
    }

def install_update(progress: Callable[[int, str], None] | None = None) -> dict:
    def report(percent: int, stage: str) -> None:
        if progress:
            progress(max(0, min(100, int(percent))), stage)

    report(2, "Определение типа установки")
    is_git = (ROOT / ".git").is_dir()
    previous_version = _load_version()
    previous_requirements_hash = str(previous_version.get("requirements_sha256") or "")

    if is_git:
        # Git сам хранит полную историю и позволяет откатиться на резервную ветку.
        # Не копируем всю программу поверх уже имеющегося Git backup.
        result = _install_git(report)
        try:
            sync_result = sync_from_repository()
        except Exception as exc:
            raise UpdateError("Код обновлён, но объединение снимков базы не завершилось: {}".format(exc)) from exc
        if not result.get("updated"):
            report(100, "Установлена последняя версия")
            return {
                "updated": False,
                "message": "Код уже актуален. База синхронизирована; восстановлено медиафайлов: {}.".format(
                    (sync_result.get("media_sync") or {}).get("inserted", 0)
                ),
                "database_sync": sync_result,
            }

        current_hash = _requirements_hash()
        requirements_changed = bool(result.get("requirements_changed"))
        dependency_fingerprint_changed = bool(
            previous_requirements_hash and previous_requirements_hash != current_hash
        )
        # Для уже работающего Git-клона отсутствие старого fingerprint само по себе
        # не повод запускать долгий pip install. Устанавливаем пакеты только если
        # requirements.txt изменился в обновлении или известный fingerprint отличается.
        if requirements_changed or dependency_fingerprint_changed:
            _install_dependencies(report)
        else:
            report(88, "Зависимости не изменились — установка пропущена")

        latest = str(result["latest"])
        _write_version(latest, "git")
        installed = _git("rev-parse", "HEAD")
        verified = subprocess.run(
            ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", latest, installed],
            capture_output=True, text=True, timeout=30,
        )
        if verified.returncode != 0:
            raise UpdateError("Проверка после обновления не пройдена: commit GitHub не входит в установленную историю.")
        report(100, "Обновление завершено")
        return {
            "updated": True,
            "backup_branch": result.get("backup_branch"),
            "message": "Обновление установлено. База объединена; восстановлено медиафайлов: {}.".format(
                (sync_result.get("media_sync") or {}).get("inserted", 0)
            ),
            "database_sync": sync_result,
            "restart_required": True,
            "current": installed[:12],
            "latest": latest[:12],
        }

    # ZIP-установка не имеет Git-истории — для неё сохраняем полноценный backup.
    check = check_update()
    if not check["available"]:
        report(100, "Установлена последняя версия")
        return {"updated": False, "message": "Установлена последняя версия.", **check}

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    report(5, "Создание резервной копии")
    backup = _create_backup(stamp)
    _install_archive(check["latest"], report)

    current_hash = _requirements_hash()
    if _needs_dependency_install(previous_requirements_hash, current_hash):
        _install_dependencies(report)
    else:
        report(88, "Зависимости не изменились — установка пропущена")

    _write_version(check["latest"], "zip")
    report(96, "Проверка установленной версии")
    after = _load_version()
    if after.get("commit") != check["latest"]:
        raise UpdateError("Не удалось подтвердить установленную версию. Резервная копия: {}".format(backup))
    report(100, "Обновление завершено")
    return {
        "updated": True, "backup_path": str(backup), "installation_type": "zip",
        "message": "Обновление установлено. Настройки, база данных и виртуальное окружение сохранены.",
        "restart_required": True, "current": check["latest"][:12], "latest": check["latest"][:12],
    }
