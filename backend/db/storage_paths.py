"""Single local data root for the OSINT Panel.

All new user data stays under <project>/data and is excluded from Git.
Legacy directories are read-only compatibility locations; no automatic migration
or deletion is performed by this module.
"""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = PROJECT_ROOT
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
BACKUPS_DIR = DATA_DIR / "backups"
EXPORTS_DIR = DATA_DIR / "exports"
LOGS_DIR = DATA_DIR / "logs"

# Read-only locations used by older releases.
LEGACY_EVIDENCE_DIRS = (
    DATA_DIR / "evidence_files",
    PROJECT_ROOT / "backend" / "evidence_files",
)
LEGACY_PEOPLE_UPLOADS_DIR = PROJECT_ROOT / "БАЗА ЛЮДЕЙ" / "data" / "uploads"


def ensure_storage_dirs():
    """Create the canonical folders without moving or modifying existing files."""
    for path in (DATA_DIR, UPLOADS_DIR, BACKUPS_DIR, EXPORTS_DIR, LOGS_DIR):
        path.mkdir(parents=True, exist_ok=True)
