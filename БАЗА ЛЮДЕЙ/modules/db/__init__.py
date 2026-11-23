"""
Модули базы данных. Имя файла = имя функции.
"""
from modules.db.ensure_dirs import ensure_dirs
from modules.db.get_connection import get_connection
from modules.db.init_db import init_db
from modules.db.migrate_legacy_db import migrate_legacy_db
from modules.db.normalize_phone import normalize_phone
from modules.db.get_or_create_person import get_or_create_person
from modules.db.add_record import add_record
from modules.db.update_record import update_record
from modules.db.delete_record import delete_record
from modules.db.get_person_tags import get_person_tags
from modules.db.get_all_people import get_all_people
from modules.db.get_person import get_person
from modules.db.update_person import update_person
from modules.db.delete_person import delete_person
from modules.db.add_media import add_media
from modules.db.delete_media import delete_media
from modules.db.get_all_tags import get_all_tags
from modules.db.create_tag import create_tag
from modules.db.delete_tag import delete_tag
from modules.db.set_person_tags import set_person_tags
from modules.db.get_stats import get_stats
from modules.db.get_export_rows import get_export_rows
from modules.db.backup_database import backup_database
from modules.db.add_social_profile import add_social_profile
from modules.db.add_alias import add_alias
from modules.db.get_social_profiles import get_social_profiles
from modules.db.get_aliases import get_aliases
from modules.db.find_person_candidates import find_person_candidates
from modules.db.apply_profile import apply_profile
from modules.db.migrate_schema import migrate_schema
from modules.db.add_extra_phone import add_extra_phone
from modules.db.delete_extra_phone import delete_extra_phone
from modules.db.get_extra_phones import get_extra_phones
from modules.db.delete_alias import delete_alias
from modules.db.delete_social_profile import delete_social_profile
from modules.db.find_person_by_phone import find_person_by_phone
from modules.db.merge_people import merge_people

__all__ = [
    "ensure_dirs", "get_connection", "init_db", "migrate_legacy_db", "migrate_schema",
    "normalize_phone", "get_or_create_person", "add_record", "update_record",
    "delete_record", "get_person_tags", "get_all_people", "get_person",
    "update_person", "delete_person", "add_media", "delete_media",
    "get_all_tags", "create_tag", "delete_tag", "set_person_tags",
    "get_stats", "get_export_rows", "backup_database",
    "add_social_profile", "add_alias", "get_social_profiles", "get_aliases",
    "find_person_candidates", "apply_profile",
    "add_extra_phone", "delete_extra_phone", "get_extra_phones",
    "delete_alias", "delete_social_profile", "find_person_by_phone", "merge_people",
]
