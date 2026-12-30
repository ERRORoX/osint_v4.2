import atexit
"""
Точка входа backend: API для панели. Не содержит логики инструментов — только маршруты и вызовы.
"""
import io
import hashlib
import mimetypes
import csv
import base64
import json
import os
import re
import secrets
import platform
import shutil
import sys
import threading
import uuid
import zipfile
from urllib.parse import quote, urlparse, urlencode, urljoin
import ipaddress
import socket
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

# Запуск из корня проекта: python backend/app.py
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
_IP_RDAP_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "ip-rdap", "frontend")
_NMAP_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "nmap", "frontend")
_PHONE_LOOKUP_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "phone-lookup", "frontend")
_PERSON_INTELLIGENCE_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "person-intelligence", "frontend")
_PEOPLE_DATABASE_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "people-database", "frontend")
_INTELLIGENCE_CENTER_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "intelligence-center", "frontend")
_DOMAIN_WORKSPACE_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "domain-workspace", "frontend")
_CORPORATE_INTELLIGENCE_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "corporate-intelligence", "frontend")
_USERNAME_WORKSPACE_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "username-workspace", "frontend")
_AI_AGENT_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "ai-agent", "frontend")
_HISTORY_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "history", "frontend")
_GOOGLE_OSINT_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "google-osint", "frontend")
_SPIDERFOOT_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "spiderfoot", "frontend")
_KAMITEKA_LAB_FRONTEND_DIR = os.path.join(_PROJECT_ROOT, "tools", "kamiteka-lab", "frontend")
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from flask import Flask, request, jsonify, send_from_directory, send_file, Response, redirect

from datetime import datetime, timezone, timedelta

from db import init_db, save_run, get_run_history, get_last_successful_run, delete_run, clear_runs
from db.graph_store import (get_graph_data, merge_graph_data, replace_graph_data, clear_graph_data, list_investigations, create_investigation, activate_investigation, rename_investigation, delete_investigation, list_investigation_notes, create_investigation_note, delete_investigation_note, get_graph_changes, get_graph_timeline, get_graph_replay, get_cross_investigation_entities)
from db.intelligence_store import list_findings, list_all_findings, save_finding, delete_finding
from db.source_report_store import create_source_report, list_source_reports
from db.assistant_import_store import create_assistant_import, list_assistant_imports, get_assistant_import
from db.people_auto_import import extract_contact_candidates, extract_structured_contact
from db.pdf_text_extractor import extract_pdf_pages
from db.people_store import init_people_schema, list_people, get_person, create_person, update_person, add_person_relationship, delete_person, find_people_by_phone, upsert_imported_person
from db.private_people_seed import load_private_people_seed
from db.people_migration import (migrate_legacy_people_db, find_legacy_person_media_file, inspect_legacy_person_media_source, find_unique_person_media_file, find_person_media_backup_file)
from db.database import get_db, DB_PATH
from db.corporate_store import init_corporate_store, get_corporate_state, save_corporate_state, save_research_report, list_research_runs, get_research_run, update_manual_task_status, list_corporate_companies, get_corporate_company_dossier, verify_corporate_finding, get_verified_findings_for_run
from db.corporate_partner_seed import (
    load_kamiteka_partner_seed, load_kamiteka_contact_seed,
    load_kamiteka_profile_seed, load_kamiteka_partner_verification_seed,
)
from db.corporate_kamiteka_partner_network_20261228 import load_kamiteka_partner_network_supplement
from db.corporate_kamiteka_manufacturer_side_confirmation_20261228 import load_kamiteka_manufacturer_side_confirmation
from db.corporate_kamiteka_volter_address_registry_refresh_20261230 import load_kamiteka_volter_address_registry_refresh
from db.corporate_kamiteka_lemans_footprint_verification_20261230 import load_kamiteka_lemans_manufacturer_contacts_commercial_footprint
from db.corporate_kamiteka_volter_corporate_link_refresh_20261230 import load_kamiteka_volter_corporate_link_refresh
from db.corporate_kamiteka_tigemma_thunderlaser_refresh_20261230 import load_kamiteka_tigemma_thunderlaser_refresh
from db.corporate_kamiteka_five_brand_partner_primary_source_crosscheck_20261230 import load_kamiteka_five_brand_partner_primary_source_crosscheck
from db.corporate_kamiteka_five_brand_secondary_source_followup_20261230 import load_kamiteka_five_brand_secondary_source_followup
from db.corporate_kamiteka_five_brand_market_channel_refresh_20261230 import load_kamiteka_five_brand_market_channel_refresh
from db.corporate_kamiteka_client_partner_assignment_refresh_20261230 import load_kamiteka_client_partner_assignment_refresh
from db.corporate_kamiteka_brand_project_claims_refresh_20261230 import load_kamiteka_brand_project_claims_refresh
from db.corporate_kamiteka_individual_installation_detail_review_20261230 import load_kamiteka_individual_installation_detail_review
from db.corporate_kamiteka_bochu_baltic_channel_crosscheck_20261230 import load_kamiteka_bochu_baltic_channel_crosscheck
from db.corporate_kamiteka_bochu_channel_market_context_20261230 import load_kamiteka_bochu_channel_market_context
from db.corporate_kamiteka_bochu_official_channel_check_20261230 import load_kamiteka_bochu_official_channel_check
from db.corporate_kamiteka_sherlock_bochu_domain_queries_20261230 import load_kamiteka_sherlock_bochu_domain_queries
from db.corporate_kamiteka_sherlock_ozgenc_domain_query_20261230 import load_kamiteka_sherlock_ozgenc_domain_query
from db.corporate_kamiteka_sherlock_tigemma_domain_query_20261230 import load_kamiteka_sherlock_tigemma_domain_query
from db.corporate_kamiteka_sherlock_transfluid_domain_query_20261230 import load_kamiteka_sherlock_transfluid_domain_query
from db.corporate_kamiteka_transfluid_official_sales_network_crosscheck_20261230 import load_kamiteka_transfluid_official_sales_network_crosscheck
from db.corporate_kamiteka_transfluid_manufacturer_confirmation_route_20261230 import load_kamiteka_transfluid_manufacturer_confirmation_route
from db.corporate_kamiteka_nanxing_channel_crosscheck_20261230 import load_kamiteka_nanxing_channel_crosscheck
from db.corporate_kamiteka_bochu_channel_status_refresh_20261230 import load_kamiteka_bochu_channel_status_refresh
from db.corporate_kamiteka_davi_eurostamp_channel_crosscheck_20261230 import load_kamiteka_davi_eurostamp_channel_crosscheck
from db.corporate_kamiteka_hidroliksan_wicam_channel_crosscheck_20261230 import load_kamiteka_hidroliksan_wicam_channel_crosscheck
from db.corporate_kamiteka_sherlock_query_log_20261230 import load_kamiteka_sherlock_query_log
from db.corporate_kamiteka_brand_scope_followup_20261230 import load_kamiteka_brand_scope_followup
from db.corporate_kamiteka_partner_network_completion_20261230 import load_kamiteka_partner_network_completion
from db.corporate_kamiteka_manufacturer_directory_and_brand_relationship_refresh_20261230 import load_kamiteka_manufacturer_directory_brand_relationship_refresh
from db.corporate_kamiteka_homepage_partner_claims_20261230 import load_kamiteka_homepage_partner_claims
from db.corporate_kamiteka_independent_channel_expansion_20261230 import load_kamiteka_independent_channel_expansion
from db.corporate_kamiteka_independent_media_and_channel_followup_20261230 import load_kamiteka_independent_media_and_channel_followup
from db.corporate_kamiteka_ip_domain_infrastructure_20261230 import load_kamiteka_ip_domain_infrastructure
from db.corporate_kamiteka_product_bom_service_claims_20261230 import load_kamiteka_product_bom_service_claims
from db.corporate_kamiteka_partner_scope_cleanup_20261230 import cleanup_kamiteka_partner_scope
from modules.corporate_intelligence.profile_enrichment import enrich_company_profile
from db.storage_paths import (UPLOADS_DIR, BACKUPS_DIR, LEGACY_EVIDENCE_DIRS, LEGACY_PEOPLE_UPLOADS_DIR, ensure_storage_dirs)
from db.attachment_store import (MAX_FILE_BYTES, save_attachment_bytes, list_attachments, get_attachment, delete_attachment, delete_attachments_for_investigation)
from tools import get_all_tools, get_tool, run_tool as _run_tool
from db.run_recorder import record_tool_run
from db.data_center_search import search_data_center
from tools.tool_formgrab import add_capture, get_captures, get_grab_page_html, get_or_create_token
from settings_keys import get_keys_for_api, save_keys_from_api, load_env_into_os

from css_bundle import BUNDLE_TOOL_IDS, build_tool_css_bundle
from module_registry import discover_modules, get_navigation_modules
from module_runtime import get_runtime_module_issues
from update_manager import check_update, install_update, publish_changes, UpdateError
from tool_manager import inspect_tools, install_missing_tools, inspect_public_tunnel, install_public_tunnel
from public_tunnel_runtime import enable as enable_public_tunnel, disable as disable_public_tunnel, status as public_tunnel_status
atexit.register(disable_public_tunnel)
from spiderfoot_manager import (get_spiderfoot_catalog, create_spiderfoot_scan, list_spiderfoot_scans, get_spiderfoot_scan, stop_spiderfoot_scan, export_spiderfoot_scan)
from spiderfoot_graph import build_spiderfoot_graph_payload
from graph_conflicts import detect_finding_conflicts
from android_device_manager import register_android_device_routes


def _audit_person_change(conn, person_id, action, old_value=None, new_value=None):
    """Записывает событие дочернего объекта в историю профиля."""
    conn.execute(
        """INSERT INTO person_audit_log
           (action, entity_type, entity_id, old_value, new_value, created_at)
           VALUES (?, 'person', ?, ?, ?, ?)""",
        (str(action)[:80], int(person_id),
         json.dumps(old_value if old_value is not None else {}, ensure_ascii=False, default=str),
         json.dumps(new_value if new_value is not None else {}, ensure_ascii=False, default=str),
         datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )


# Background update job state for the local UI.
_UPDATE_JOB_LOCK = threading.Lock()
_UPDATE_JOB = None

# Background dependency installation state for live Settings progress.
_DEPENDENCY_JOB_LOCK = threading.Lock()
_DEPENDENCY_JOB = None


def _run_dependency_job(job_id, admin_password):
    global _DEPENDENCY_JOB
    def report(percent, stage):
        with _DEPENDENCY_JOB_LOCK:
            if _DEPENDENCY_JOB and _DEPENDENCY_JOB.get("id") == job_id:
                _DEPENDENCY_JOB.update({"progress": int(percent), "stage": str(stage)})
    try:
        result = install_missing_tools(admin_password=admin_password, progress=report)
        with _DEPENDENCY_JOB_LOCK:
            if _DEPENDENCY_JOB and _DEPENDENCY_JOB.get("id") == job_id:
                _DEPENDENCY_JOB.update({"state": "completed", "progress": 100,
                                        "stage": "Установка завершена", "tools": result})
    except Exception as exc:
        app.logger.exception("Dependency installation job failed")
        with _DEPENDENCY_JOB_LOCK:
            if _DEPENDENCY_JOB and _DEPENDENCY_JOB.get("id") == job_id:
                _DEPENDENCY_JOB.update({"state": "error", "stage": "Ошибка установки", "error": str(exc)})


# Короткоживущие state-токены OAuth OK.ru (не сохраняются в .env).
_OKRU_OAUTH_STATES = {}
_OKRU_OAUTH_STATE_LOCK = threading.Lock()


def _run_update_job(job_id):
    global _UPDATE_JOB
    def report(percent, stage):
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get('id') == job_id:
                _UPDATE_JOB.update({'progress': percent, 'stage': stage})
    try:
        result = install_update(progress=report)
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get('id') == job_id:
                _UPDATE_JOB.update({'state': 'completed', 'progress': 100, 'stage': 'Обновление завершено', 'result': result})
        if result.get('updated'):
            threading.Timer(3.0, lambda: os._exit(75)).start()
    except Exception as exc:
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get('id') == job_id:
                _UPDATE_JOB.update({'state': 'error', 'stage': 'Ошибка обновления', 'error': str(exc)})


def _run_publish_job(job_id):
    global _UPDATE_JOB
    def report(percent, stage):
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get("id") == job_id:
                _UPDATE_JOB.update({"progress": percent, "stage": stage})
    try:
        result = publish_changes(progress=report)
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get("id") == job_id:
                _UPDATE_JOB.update({"state": "completed", "progress": 100,
                                    "stage": "Отправка завершена", "result": result})
    except Exception as exc:
        with _UPDATE_JOB_LOCK:
            if _UPDATE_JOB and _UPDATE_JOB.get("id") == job_id:
                _UPDATE_JOB.update({"state": "error", "stage": "Ошибка отправки", "error": str(exc)})

import requests
from bs4 import BeautifulSoup

app = Flask(__name__, static_folder="../static", static_url_path="")
# API and frontend are served from one origin; do not enable wildcard CORS.

# Публичный доступ без встроенной Basic Auth.

# Создать единые локальные каталоги до инициализации SQLite.
# Это не перемещает, не объединяет и не очищает существующие пользовательские данные.
ensure_storage_dirs()

# Инициализация БД и загрузка ключей из .env при старте
init_db()
init_corporate_store()
# Каждый seed/refresh загружается независимо: сбой одного набора не должен
# блокировать все последующие записи корпоративного досье.
def _run_kamiteka_startup_loader(result_name, loader):
    try:
        globals()[result_name] = loader()
    except Exception:
        globals()[result_name] = {"status": "error"}
        app.logger.exception("Не удалось выполнить загрузчик KAMITEKA: %s", result_name)


for _result_name, _loader in (
    ("KAMITEKA_PARTNER_SEED_RESULT", load_kamiteka_partner_seed),
    ("KAMITEKA_CONTACT_SEED_RESULT", load_kamiteka_contact_seed),
    ("KAMITEKA_PROFILE_SEED_RESULT", load_kamiteka_profile_seed),
    ("KAMITEKA_PARTNER_VERIFICATION_RESULT", load_kamiteka_partner_verification_seed),
    ("KAMITEKA_PARTNER_NETWORK_RESULT", load_kamiteka_partner_network_supplement),
    ("KAMITEKA_MANUFACTURER_SIDE_CONFIRMATION_RESULT", load_kamiteka_manufacturer_side_confirmation),
    ("KAMITEKA_VOLTER_ADDRESS_REGISTRY_REFRESH_RESULT", load_kamiteka_volter_address_registry_refresh),
    ("KAMITEKA_LEMANS_FOOTPRINT_VERIFICATION_RESULT", load_kamiteka_lemans_manufacturer_contacts_commercial_footprint),
    ("KAMITEKA_VOLTER_CORPORATE_LINK_REFRESH_RESULT", load_kamiteka_volter_corporate_link_refresh),
    ("KAMITEKA_TIGEMMA_THUNDERLASER_REFRESH_RESULT", load_kamiteka_tigemma_thunderlaser_refresh),
    ("KAMITEKA_FIVE_BRAND_PARTNER_CROSSCHECK_RESULT", load_kamiteka_five_brand_partner_primary_source_crosscheck),
    ("KAMITEKA_FIVE_BRAND_SECONDARY_FOLLOWUP_RESULT", load_kamiteka_five_brand_secondary_source_followup),
    ("KAMITEKA_FIVE_BRAND_MARKET_CHANNEL_RESULT", load_kamiteka_five_brand_market_channel_refresh),
    ("KAMITEKA_CLIENT_PARTNER_ASSIGNMENT_REFRESH_RESULT", load_kamiteka_client_partner_assignment_refresh),
    ("KAMITEKA_BRAND_PROJECT_CLAIMS_RESULT", load_kamiteka_brand_project_claims_refresh),
    ("KAMITEKA_INDIVIDUAL_INSTALLATION_DETAIL_REVIEW_RESULT", load_kamiteka_individual_installation_detail_review),
    ("KAMITEKA_BOCHU_BALTIC_CHANNEL_RESULT", load_kamiteka_bochu_baltic_channel_crosscheck),
    ("KAMITEKA_BOCHU_CHANNEL_MARKET_CONTEXT_RESULT", load_kamiteka_bochu_channel_market_context),
    ("KAMITEKA_BOCHU_OFFICIAL_CHANNEL_CHECK_RESULT", load_kamiteka_bochu_official_channel_check),
    ("KAMITEKA_SHERLOCK_BOCHU_DOMAIN_QUERIES_RESULT", load_kamiteka_sherlock_bochu_domain_queries),
    ("KAMITEKA_SHERLOCK_OZGENC_DOMAIN_QUERY_RESULT", load_kamiteka_sherlock_ozgenc_domain_query),
    ("KAMITEKA_SHERLOCK_TIGEMMA_DOMAIN_QUERY_RESULT", load_kamiteka_sherlock_tigemma_domain_query),
    ("KAMITEKA_SHERLOCK_TRANSFLUID_DOMAIN_QUERY_RESULT", load_kamiteka_sherlock_transfluid_domain_query),
    ("KAMITEKA_TRANSFLUID_OFFICIAL_SALES_NETWORK_RESULT", load_kamiteka_transfluid_official_sales_network_crosscheck),
    ("KAMITEKA_TRANSFLUID_MANUFACTURER_CONFIRMATION_ROUTE_RESULT", load_kamiteka_transfluid_manufacturer_confirmation_route),
    ("KAMITEKA_NANXING_CHANNEL_CROSSCHECK_RESULT", load_kamiteka_nanxing_channel_crosscheck),
    ("KAMITEKA_BOCHU_CHANNEL_STATUS_REFRESH_RESULT", load_kamiteka_bochu_channel_status_refresh),
    ("KAMITEKA_DAVI_EUROSTAMP_CHANNEL_CROSSCHECK_RESULT", load_kamiteka_davi_eurostamp_channel_crosscheck),
    ("KAMITEKA_HIDROLIKSAN_WICAM_CHANNEL_CROSSCHECK_RESULT", load_kamiteka_hidroliksan_wicam_channel_crosscheck),
    ("KAMITEKA_SHERLOCK_QUERY_LOG_RESULT", load_kamiteka_sherlock_query_log),
    ("KAMITEKA_BRAND_SCOPE_FOLLOWUP_RESULT", load_kamiteka_brand_scope_followup),
    ("KAMITEKA_PARTNER_NETWORK_COMPLETION_RESULT", load_kamiteka_partner_network_completion),
    ("KAMITEKA_MANUFACTURER_DIRECTORY_REFRESH_RESULT", load_kamiteka_manufacturer_directory_brand_relationship_refresh),
    ("KAMITEKA_HOMEPAGE_PARTNER_CLAIMS_RESULT", load_kamiteka_homepage_partner_claims),
    ("KAMITEKA_INDEPENDENT_CHANNEL_EXPANSION_RESULT", load_kamiteka_independent_channel_expansion),
    ("KAMITEKA_INDEPENDENT_MEDIA_FOLLOWUP_RESULT", load_kamiteka_independent_media_and_channel_followup),
    ("KAMITEKA_IP_DOMAIN_INFRASTRUCTURE_RESULT", load_kamiteka_ip_domain_infrastructure),
    ("KAMITEKA_PRODUCT_BOM_SERVICE_CLAIMS_RESULT", load_kamiteka_product_bom_service_claims),
):
    _run_kamiteka_startup_loader(_result_name, _loader)
del _result_name, _loader

# Очистка выполняется отдельно, чтобы ошибка одного источника не пропустила её.
try:
    KAMITEKA_PARTNER_SCOPE_CLEANUP_RESULT = cleanup_kamiteka_partner_scope()
except Exception:
    KAMITEKA_PARTNER_SCOPE_CLEANUP_RESULT = {"status": "error"}
    app.logger.exception("Не удалось очистить досье KAMITEKA от данных вне задачи о партнёрах")

init_people_schema()
try:
    load_private_people_seed()
except Exception:
    app.logger.exception("Не удалось загрузить локальный приватный seed-профиль People Database")
# Legacy PeopleDB import is deliberately manual. Starting the panel must not
# copy or alter personal records/files without the user's explicit action.
PEOPLE_MIGRATION_RESULT = {"status": "manual-required"}
load_env_into_os()


def run_tool(tool_id, params):
    """Execute a registered tool and centrally persist its completed result."""
    investigation_id = list_investigations().get("active_id")
    result = _run_tool(tool_id, params)
    if isinstance(result, dict) and not result.get("started"):
        try:
            saved_result = result
            saved_params = params if isinstance(params, dict) else {}
            if tool_id == "google-osint" and result.get("success"):
                sources = result.get("results") if isinstance(result.get("results"), dict) else {}
                saved_result = {
                    "success": True,
                    "summary": result.get("summary") or {},
                    "results": {
                        name: {
                            "success": bool(item.get("success")),
                            "status": item.get("status"),
                            "stats": item.get("stats") or {},
                        }
                        for name, item in sources.items() if isinstance(item, dict)
                    },
                    "privacy_note": "Сохранены только статусы источников; подробные результаты не копируются.",
                }
                saved_params = {"email": str(saved_params.get("email") or ""), "authorized": True}
            record_tool_run(
                tool_id,
                saved_params,
                saved_result if result.get("success") else None,
                result.get("error"),
                investigation_id=investigation_id,
            )
        except Exception:
            app.logger.exception("Could not persist completed tool run: %s", tool_id)
    return result


def _nominatim_reverse_geocode(lat: float, lon: float):
    """Текстовый адрес по координатам (Nominatim). При ошибке сети/ответа — None."""
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"format": "json", "lat": lat, "lon": lon, "zoom": 18, "addressdetails": 1},
            headers={"User-Agent": "OSINT-Panel-EXIF/1.0"},
            timeout=8,
        )
        if resp.status_code != 200:
            return None
        nd = resp.json() or {}
        display_name = (nd.get("display_name") or "").strip()
        address = nd.get("address") if isinstance(nd.get("address"), dict) else {}
        if not display_name and not address:
            return None
        return {"display_name": display_name, "address": address}
    except Exception:
        return None


@app.route("/admin/database/", methods=["GET"])
def admin_database_page():
    # Legacy URL: the Data Center is now the single user-facing storage interface.
    return redirect("/modules/intelligence-center/", code=302)

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/p/<tool_id>")
def tool_page_no_slash(tool_id: str):
    """Редирект на URL со слэшем (как у каталога страницы)."""
    return redirect(f"/p/{tool_id}/", code=302)


@app.route("/p/<tool_id>/")
def tool_page(tool_id: str):
    """Отдельная страница инструмента: static/p/<tool_id>/index.html."""
    # legacy: domain-tools теперь автономная страница /domain/
    if tool_id == "domain-tools":
        return redirect("/domain/", code=302)
    base = os.path.join(app.static_folder, "p", tool_id)
    index_path = os.path.join(base, "index.html")
    if not os.path.isfile(index_path):
        return jsonify({"error": "Страница не найдена", "tool_id": tool_id}), 404
    return send_from_directory(base, "index.html")


@app.route("/username")
def username_page_no_slash():
    """Канонический URL страницы Username со слэшем."""
    return redirect("/username/", code=302)


@app.route("/username/")
def username_page():
    """Compatibility URL for the canonical Username Workspace module."""
    return redirect("/modules/username-workspace/", code=302)


@app.route("/modules/username-workspace/", methods=["GET"])
def username_workspace_module_page():
    """Serve the canonical Username Workspace frontend."""
    return send_from_directory(_USERNAME_WORKSPACE_FRONTEND_DIR, "index.html")


@app.route("/modules/username-workspace/<path:filename>", methods=["GET"])
def username_workspace_module_assets(filename):
    """Serve static assets owned by the Username Workspace module."""
    return send_from_directory(_USERNAME_WORKSPACE_FRONTEND_DIR, filename)


@app.route("/modules/kamiteka-lab/", methods=["GET"])
def kamiteka_lab_module_page():
    """Serve the KAMITEKA OSINT lab workspace."""
    return send_from_directory(_KAMITEKA_LAB_FRONTEND_DIR, "index.html")


@app.route("/modules/kamiteka-lab/<path:filename>", methods=["GET"])
def kamiteka_lab_module_assets(filename):
    """Serve assets owned by the KAMITEKA OSINT lab."""
    return send_from_directory(_KAMITEKA_LAB_FRONTEND_DIR, filename)


@app.route("/modules/ai-agent/", methods=["GET"])
def ai_agent_module_page():
    return send_from_directory(_AI_AGENT_FRONTEND_DIR, "index.html")


@app.route("/modules/ai-agent/<path:filename>", methods=["GET"])
def ai_agent_module_assets(filename):
    return send_from_directory(_AI_AGENT_FRONTEND_DIR, filename)


@app.route("/modules/history/", methods=["GET"])
def history_module_page():
    return send_from_directory(_HISTORY_FRONTEND_DIR, "index.html")


@app.route("/modules/history/<path:filename>", methods=["GET"])
def history_module_assets(filename):
    return send_from_directory(_HISTORY_FRONTEND_DIR, filename)


@app.route("/modules/google-osint/", methods=["GET"])
def google_osint_module_page():
    return send_from_directory(_GOOGLE_OSINT_FRONTEND_DIR, "index.html")


@app.route("/modules/google-osint/<path:filename>", methods=["GET"])
def google_osint_module_assets(filename):
    return send_from_directory(_GOOGLE_OSINT_FRONTEND_DIR, filename)


@app.route("/photo")
def photo_page_no_slash():
    """Legacy URL: redirect the old Photo page to its canonical workspace."""
    return redirect("/modules/photo-workspace/", code=302)


@app.route("/photo/")
def photo_page():
    """Legacy URL: redirect the old Photo page to its canonical workspace."""
    return redirect("/modules/photo-workspace/", code=302)


@app.route("/modules/photo-workspace/", methods=["GET"])
def photo_workspace_module_page():
    """Serve the existing Photo OSINT frontend as the canonical module."""
    return send_from_directory(os.path.join(app.static_folder, "photo"), "index.html")


@app.route("/modules/photo-workspace/<path:filename>", methods=["GET"])
def photo_workspace_module_assets(filename):
    """Serve CSS and JavaScript assets owned by the Photo OSINT frontend."""
    return send_from_directory(os.path.join(app.static_folder, "photo"), filename)


@app.route("/domain")
def domain_page_no_slash():
    """Канонический URL страницы Domain tools со слэшем."""
    return redirect("/domain/", code=302)


@app.route("/domain/")
def domain_page():
    """Compatibility URL for the canonical Domain Workspace module."""
    return redirect("/modules/domain-workspace/", code=302)


@app.route("/modules/corporate-intelligence/", methods=["GET"])
def corporate_intelligence_module_page():
    """Serve the Corporate Intelligence workspace."""
    response = send_from_directory(_CORPORATE_INTELLIGENCE_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/corporate-intelligence/company/<company_id>", methods=["GET"])
def corporate_intelligence_company_profile_page(company_id):
    """Serve the redesigned company dossier view backed by the shared SQLite API."""
    if not re.fullmatch(r"[a-f0-9]{24}", str(company_id or "")):
        return "Некорректный идентификатор компании.", 400
    response = send_from_directory(_CORPORATE_INTELLIGENCE_FRONTEND_DIR, "profile.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/corporate-intelligence/<path:filename>", methods=["GET"])
def corporate_intelligence_module_assets(filename):
    return send_from_directory(_CORPORATE_INTELLIGENCE_FRONTEND_DIR, filename)


@app.route("/modules/domain-workspace/", methods=["GET"])
def domain_workspace_module_page():
    """Serve the canonical Domain Workspace frontend."""
    return send_from_directory(_DOMAIN_WORKSPACE_FRONTEND_DIR, "index.html")


@app.route("/modules/domain-workspace/<path:filename>", methods=["GET"])
def domain_workspace_module_assets(filename):
    """Serve static assets owned by the Domain Workspace module."""
    return send_from_directory(_DOMAIN_WORKSPACE_FRONTEND_DIR, filename)



@app.route("/api/email/domain-analysis", methods=["POST"])
def api_email_domain_analysis():
    """Read public DNS records for the domain of an authorized email address."""
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip()
    if data.get("authorized") is not True:
        return jsonify({"success": False, "error": "Требуется подтверждение права на проверку адреса."}), 403
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+", email):
        return jsonify({"success": False, "error": "Некорректный email."}), 400
    domain = email.rsplit("@", 1)[1].lower().rstrip(".")
    def query_dns(name, record_type):
        response = requests.get(
            "https://cloudflare-dns.com/dns-query",
            params={"name": name, "type": record_type},
            headers={"accept": "application/dns-json", "User-Agent": "OSINT-Panel-DNS/1.0"},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
        answers = payload.get("Answer") or []
        return [str(item.get("data") or "").strip().strip('"') for item in answers if item.get("data")]
    records = {}
    errors = {}
    queries = {"A": (domain, "A"), "AAAA": (domain, "AAAA"), "MX": (domain, "MX"), "TXT": (domain, "TXT"), "DMARC": ("_dmarc." + domain, "TXT")}
    for key, (name, kind) in queries.items():
        try:
            records[key] = query_dns(name, kind)
        except Exception as exc:
            records[key] = []
            errors[key] = f"{type(exc).__name__}: {exc}"
    txt_records = records.get("TXT", [])
    spf = next((item for item in txt_records if item.lower().startswith("v=spf1")), None)
    dmarc = next((item for item in records.get("DMARC", []) if item.lower().startswith("v=dmarc1")), None)
    mx_hosts = []
    for item in records.get("MX", []):
        parts = item.split()
        if len(parts) >= 2:
            mx_hosts.append({"priority": parts[0], "host": parts[-1].rstrip(".")})
    return jsonify({
        "success": True, "email": email, "domain": domain,
        "records": records, "mx_hosts": mx_hosts,
        "security": {"spf": spf, "dmarc": dmarc},
        "errors": errors,
        "source": "Cloudflare DNS-over-HTTPS",
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })


@app.route("/api/photo/forensics", methods=["POST"])
def api_photo_forensics():
    """Офлайн ELA и анализ высокочастотного остатка для загруженного изображения."""
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "Загрузите файл изображения для ELA/Noise анализа."}), 400
    result = run_tool("photo-search", {"image_base64": image_b64, "forensics": True})
    if not result.get("success"):
        return jsonify({"success": False, "error": result.get("error") or "Ошибка фотофорензики."}), 400
    return jsonify(result)


@app.route("/api/photo/stego", methods=["POST"])
def api_photo_stego():
    """Офлайн-эвристики LSB-стеганографии для загруженного изображения."""
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "Загрузите файл изображения для LSB-анализа."}), 400
    result = run_tool("photo-search", {"image_base64": image_b64, "stego": True})
    if not result.get("success"):
        return jsonify({"success": False, "error": result.get("error") or "Ошибка LSB-анализа."}), 400
    return jsonify(result)


@app.route("/api/photo/sun-position", methods=["POST"])
def api_photo_sun_position():
    """Calculate solar position from GPS, EXIF local time, and an explicit UTC offset."""
    import math

    data = request.get_json(silent=True) or {}
    try:
        lat = float(data.get("latitude"))
        lon = float(data.get("longitude"))
        offset = float(data.get("utc_offset_hours", 0))
        raw_dt = str(data.get("datetime") or "").strip()
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Координаты вне допустимого диапазона.")
        if not (-14 <= offset <= 14):
            raise ValueError("UTC-смещение должно быть от -14 до +14 часов.")
        dt = None
        for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
            try:
                dt = datetime.strptime(raw_dt[:19], fmt)
                break
            except ValueError:
                continue
        if dt is None:
            raise ValueError("Укажите дату и время в формате ГГГГ:ММ:ДД ЧЧ:ММ:СС.")
        utc_dt = dt.replace(tzinfo=timezone(timedelta(hours=offset))).astimezone(timezone.utc)
        jd = utc_dt.timestamp() / 86400.0 + 2440587.5
        century = (jd - 2451545.0) / 36525.0
        geom_mean_long = (280.46646 + century * (36000.76983 + century * 0.0003032)) % 360
        geom_mean_anom = 357.52911 + century * (35999.05029 - 0.0001537 * century)
        eccentricity = 0.016708634 - century * (0.000042037 + 0.0000001267 * century)
        m = math.radians(geom_mean_anom)
        center = (math.sin(m) * (1.914602 - century * (0.004817 + 0.000014 * century))
                  + math.sin(2 * m) * (0.019993 - 0.000101 * century)
                  + math.sin(3 * m) * 0.000289)
        true_long = geom_mean_long + center
        omega = 125.04 - 1934.136 * century
        apparent_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
        mean_obliq = 23 + (26 + (21.448 - century * (46.815 + century * (0.00059 - century * 0.001813))) / 60) / 60
        obliq = mean_obliq + 0.00256 * math.cos(math.radians(omega))
        decl = math.asin(math.sin(math.radians(obliq)) * math.sin(math.radians(apparent_long)))
        y = math.tan(math.radians(obliq) / 2) ** 2
        l0 = math.radians(geom_mean_long)
        eq_time = 4 * math.degrees(
            y * math.sin(2 * l0) - 2 * eccentricity * math.sin(m)
            + 4 * eccentricity * y * math.sin(m) * math.cos(2 * l0)
            - 0.5 * y * y * math.sin(4 * l0)
            - 1.25 * eccentricity * eccentricity * math.sin(2 * m)
        )
        minutes = utc_dt.hour * 60 + utc_dt.minute + utc_dt.second / 60
        solar_minutes = (minutes + eq_time + 4 * lon) % 1440
        hour_angle = solar_minutes / 4 - 180
        ha = math.radians(hour_angle)
        lat_r = math.radians(lat)
        cos_zenith = (math.sin(lat_r) * math.sin(decl)
                      + math.cos(lat_r) * math.cos(decl) * math.cos(ha))
        elevation = 90 - math.degrees(math.acos(max(-1.0, min(1.0, cos_zenith))))
        azimuth = (math.degrees(math.atan2(
            math.sin(ha),
            math.cos(ha) * math.sin(lat_r) - math.tan(decl) * math.cos(lat_r)
        )) + 180) % 360
        shadow_azimuth = (azimuth + 180) % 360
        shadow_ratio = round(1 / math.tan(math.radians(elevation)), 3) if elevation > 0.1 else None
        return jsonify({
            "success": True,
            "solar": {
                "azimuth_deg": round(azimuth, 2),
                "elevation_deg": round(elevation, 2),
                "shadow_direction_deg": round(shadow_azimuth, 2),
                "shadow_length_per_height": shadow_ratio,
                "sun_up": elevation > 0,
            },
            "input": {
                "latitude": lat, "longitude": lon,
                "local_datetime": dt.strftime("%Y:%m:%d %H:%M:%S"),
                "utc_offset_hours": offset,
                "utc_datetime": utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
            },
            "method": "NOAA solar position approximation",
            "warning": "Расчёт задаёт направление и теоретическую длину тени вертикального объекта. Он не распознаёт тень на снимке; точность зависит от правильного часового пояса и часов камеры."
        })
    except (TypeError, ValueError) as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        app.logger.exception("Solar position calculation failed")
        return jsonify({"success": False, "error": "Не удалось рассчитать положение солнца."}), 500


@app.route("/api/exif", methods=["POST"])
def api_photo_exif():
    """
    EXIF/GPS для страницы Фото.
    Внутри использует инструмент tools/tool_photo_search.py (tool_id = photo-search).
    Body: { imageBase64, exiftool?: bool, geocode?: bool }
    geocode: опционально. По умолчанию (поле не передано или не false) — автоматически
    запрашивать адрес по Nominatim, если в метаданных есть GPS (внешний вызов только при координатах).
    Явный geocode: false — без обращения к Nominatim.
    """
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not isinstance(image_b64, str):
        return jsonify({"success": False, "error": "Изображение должно быть передано в формате Base64."}), 400
    # Максимально используем exif_inspector (ExifTool): включён по умолчанию.
    exiftool_enabled = data.get("exiftool")
    exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
    # Автогеокод по умолчанию; отключение только явным false (без кнопки на клиенте).
    geocode_enabled = data.get("geocode") is not False

    raw_fn = data.get("filename") or data.get("name") or ""
    safe_filename = None
    if isinstance(raw_fn, str):
        base = raw_fn.strip().replace("\\", "/").split("/")[-1]
        if base and ".." not in base and "\x00" not in base:
            safe_filename = base[:240]

    # Приводим к формату инструмента
    res = _run_tool(
        "photo-search",
        {
            "image_base64": image_b64,
            "geocode": geocode_enabled,
            "exiftool": exiftool_enabled,
            "filename": safe_filename,
        },
    )
    if not res.get("success"):
        try:
            save_run(
                "photo-search",
                {"filename": safe_filename or "", "geocode": geocode_enabled, "exiftool": exiftool_enabled},
                None,
                res.get("error") or "EXIF ошибка",
                investigation_id=list_investigations().get("active_id"),
            )
        except Exception:
            app.logger.exception("Failed photo EXIF run could not be saved to history")
        return jsonify({"success": False, "error": res.get("error") or "EXIF ошибка"}), 400

    # Keep the original uploaded photo in the local evidence store.
    saved_photo = None
    try:
        encoded = image_b64.split(",", 1)[1] if image_b64.startswith("data:") and "," in image_b64 else image_b64
        if not isinstance(encoded, str) or len(encoded) > (MAX_FILE_BYTES * 4 // 3 + 4096):
            raise ValueError("Размер исходного изображения превышает лимит хранилища.")
        photo_bytes = base64.b64decode(encoded, validate=True)
        extension = os.path.splitext(safe_filename or "")[1].lower()
        if extension not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}:
            if photo_bytes.startswith(bytes.fromhex("ffd8ff")):
                extension = ".jpg"
            elif photo_bytes.startswith(bytes.fromhex("89504e470d0a1a0a")):
                extension = ".png"
            elif photo_bytes.startswith((b"GIF87a", b"GIF89a")):
                extension = ".gif"
            elif len(photo_bytes) >= 12 and photo_bytes[:4] == b"RIFF" and photo_bytes[8:12] == b"WEBP":
                extension = ".webp"
            elif photo_bytes.startswith(b"BM"):
                extension = ".bmp"
            else:
                extension = ""
        if not extension:
            raise ValueError("Не удалось определить формат исходного изображения.")
        investigation_id = list_investigations().get("active_id")
        saved_photo = save_attachment_bytes(
            photo_bytes,
            (os.path.splitext(safe_filename or "photo")[0] or "photo") + extension,
            investigation_id=investigation_id,
            source_tool="photo-search",
        )
    except Exception as exc:
        app.logger.warning("Original photo was not saved to Data Center: %s", exc)

    gps = res.get("gps") if isinstance(res.get("gps"), dict) else None
    gps_out = None
    if gps and "latitude" in gps and "longitude" in gps:
        lat = float(gps["latitude"])
        lon = float(gps["longitude"])
        if -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0.0 and lon == 0.0):
            gps_out = {
                "present": True, "valid": True,
                "latitude": lat,
                "longitude": lon,
                "openStreetMapUrl": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=14/{lat}/{lon}",
                "googleMapsUrl": f"https://www.google.com/maps?q={lat},{lon}",
                "yandexMapsUrl": f"https://yandex.ru/maps/?pt={lon},{lat}&z=14&l=map",
                "note": gps.get("note") or "",
            }
        else:
            gps_out = {
                "present": True, "valid": False,
                "raw_latitude": lat, "raw_longitude": lon,
                "note": "GPS-теги присутствуют, но координаты равны 0,0 или выходят за допустимый диапазон. Местоположение не определено.",
            }

    # ExifTool — резервный и более полный источник тегов. Значения могут
    # приходить как обычные скаляры или как структуры {"id": ..., "val": ...}.
    exiftool_blob = res.get("exiftool") if isinstance(res.get("exiftool"), dict) else None
    exiftool_record = (
        exiftool_blob.get("record")
        if exiftool_blob and isinstance(exiftool_blob.get("record"), dict)
        else {}
    )

    def _et_value(*suffixes):
        for suffix in suffixes:
            for tag, raw_value in exiftool_record.items():
                if str(tag).endswith(":" + suffix) or str(tag) == suffix:
                    if isinstance(raw_value, dict):
                        return raw_value.get("val", raw_value.get("value"))
                    return raw_value
        return None

    gps_tag_names = ("GPSLatitude", "GPSLongitude", "GPSLatitudeRef", "GPSLongitudeRef",
                     "GPSPosition", "GPSVersionID")
    gps_tags_present = any(_et_value(name) is not None for name in gps_tag_names)
    if not gps_out:
        try:
            lat2 = _et_value("GPSLatitude")
            lon2 = _et_value("GPSLongitude")
            if lat2 is not None and lon2 is not None:
                lat2, lon2 = float(lat2), float(lon2)
                if not (lat2 == 0.0 and lon2 == 0.0) and -90 <= lat2 <= 90 and -180 <= lon2 <= 180:
                    gps_out = {
                        "present": True, "valid": True,
                        "latitude": lat2, "longitude": lon2,
                        "openStreetMapUrl": f"https://www.openstreetmap.org/?mlat={lat2}&mlon={lon2}#map=14/{lat2}/{lon2}",
                        "googleMapsUrl": f"https://www.google.com/maps?q={lat2},{lon2}",
                        "yandexMapsUrl": f"https://yandex.ru/maps/?pt={lon2},{lat2}&z=14&l=map",
                        "note": "GPS извлечён из ExifTool.",
                    }
                else:
                    gps_out = {
                        "present": True, "valid": False,
                        "raw_latitude": lat2, "raw_longitude": lon2,
                        "note": "GPS-теги присутствуют, но координаты равны 0,0 или выходят за допустимый диапазон. Местоположение не определено.",
                    }
        except (TypeError, ValueError):
            if gps_tags_present:
                gps_out = {"present": True, "valid": False,
                           "note": "GPS-теги присутствуют, но координаты не удалось корректно разобрать."}
    if not gps_out:
        gps_out = {
            "present": gps_tags_present, "valid": False,
            "note": "GPS-теги обнаружены, но координаты отсутствуют." if gps_tags_present
                    else "GPS-теги в файле не обнаружены.",
        }

    # Если есть geocode от ExifTool — добавим адресные поля в gps_out
    if gps_out and exiftool_blob and isinstance(exiftool_blob.get("geocode"), dict):
        geo = exiftool_blob.get("geocode") or {}
        if isinstance(geo, dict):
            display_name = (geo.get("display_name") or "").strip()
            addr = geo.get("address") if isinstance(geo.get("address"), dict) else None
            if display_name:
                gps_out["display_name"] = display_name
            if addr:
                gps_out["address"] = addr

    # Координаты из Pillow, а ExifTool отключён / геокод в модуле не сработал — добираем адрес здесь
    if (
        gps_out
        and geocode_enabled
        and not (gps_out.get("display_name") or "").strip()
        and "latitude" in gps_out
        and "longitude" in gps_out
    ):
        fb = _nominatim_reverse_geocode(float(gps_out["latitude"]), float(gps_out["longitude"]))
        if fb:
            if fb.get("display_name"):
                gps_out["display_name"] = fb["display_name"]
            if fb.get("address") and not gps_out.get("address"):
                gps_out["address"] = fb["address"]

    exif_summary = res.get("exif_summary") if isinstance(res.get("exif_summary"), dict) else {}

    # Pillow может не раскрыть часть IFD/GPS/производительских тегов.
    # Дополним сводку значениями ExifTool, не затирая уже распознанные поля.
    exiftool_aliases = {
        "Make": ("Make",), "Model": ("Model",), "LensModel": ("LensModel",),
        "BodySerialNumber": ("SerialNumber", "BodySerialNumber"),
        "DateTime": ("ModifyDate", "DateTime"), "DateTimeOriginal": ("DateTimeOriginal",),
        "DateTimeDigitized": ("CreateDate", "DateTimeDigitized"),
        "Software": ("Software",), "Artist": ("Artist",), "Copyright": ("Copyright",),
        "ISOSpeedRatings": ("ISO",), "PhotographicSensitivity": ("ISO",),
        "ExposureTime": ("ExposureTime",), "FNumber": ("FNumber",),
        "FocalLength": ("FocalLength",), "FocalLengthIn35mmFilm": ("FocalLengthIn35mmFormat",),
        "Flash": ("Flash",), "WhiteBalance": ("WhiteBalance",),
        "MeteringMode": ("MeteringMode",), "ExposureProgram": ("ExposureProgram",),
        "Orientation": ("Orientation",), "ImageUniqueID": ("ImageUniqueID",),
    }
    for target, aliases in exiftool_aliases.items():
        if exif_summary.get(target) in (None, ""):
            value = _et_value(*aliases)
            if value not in (None, ""):
                exif_summary[target] = value

    camera_keys = ("Make", "Model", "LensModel", "BodySerialNumber")
    dates_keys = ("DateTime", "DateTimeOriginal", "DateTimeDigitized")
    soft_keys = ("Software", "Artist", "Copyright")
    camera = {k: exif_summary.get(k) for k in camera_keys if exif_summary.get(k) not in (None, "")}
    dates = {k: exif_summary.get(k) for k in dates_keys if exif_summary.get(k) not in (None, "")}
    software = {k: exif_summary.get(k) for k in soft_keys if exif_summary.get(k) not in (None, "")}

    shoot_keys = (
        "ISOSpeedRatings",
        "PhotographicSensitivity",
        "ExposureTime",
        "FNumber",
        "FocalLength",
        "FocalLengthIn35mmFilm",
        "Flash",
        "WhiteBalance",
        "MeteringMode",
        "ExposureProgram",
        "Orientation",
    )
    def _shoot_json(v):
        try:
            if hasattr(v, "numerator") and hasattr(v, "denominator"):
                n, d = int(v.numerator), int(v.denominator)
                return [n, d] if d else n
        except Exception:
            pass
        if isinstance(v, (bytes, bytearray)):
            return v.decode("utf-8", errors="replace")
        return v

    shooting = {}
    for k in shoot_keys:
        v = exif_summary.get(k)
        if v in (None, ""):
            continue
        if isinstance(v, (list, tuple)) and len(v) == 0:
            continue
        shooting[k] = _shoot_json(v)

    # Риски приватности (для UI)
    privacy = []
    if gps_out:
        privacy.append("GPS координаты присутствуют (может раскрыть место съёмки).")
    if exif_summary.get("BodySerialNumber"):
        privacy.append("Серийный номер корпуса/камеры присутствует.")
    if exif_summary.get("ImageUniqueID"):
        privacy.append("ImageUniqueID присутствует (может быть уникальным идентификатором).")
    if exif_summary.get("Artist"):
        privacy.append("Поле Artist присутствует (автор/владелец).")
    if exif_summary.get("Copyright"):
        privacy.append("Поле Copyright присутствует (правообладатель).")
    if exif_summary.get("Software"):
        privacy.append("Поле Software присутствует (ПО/устройство).")

    # В UI не нужны мегабайты detective_report / formatted / record — только факт ошибки ExifTool
    et_full = res.get("exiftool")
    exiftool_lite = None
    if isinstance(et_full, dict):
        exiftool_lite = {}
        if et_full.get("error"):
            exiftool_lite["error"] = et_full["error"]
        if et_full.get("skipped"):
            exiftool_lite["skipped"] = True

    exiftool_tag_count = None
    if isinstance(et_full, dict) and isinstance(et_full.get("record"), dict):
        exiftool_tag_count = len(et_full["record"])

    response_data = {
        "success": True,
        "gps": gps_out,
        "camera": camera,
        "dates": dates,
        "software": software,
        "shooting": shooting,
        "privacy": privacy,
        "hashes": res.get("hashes"),
        "perceptual": res.get("perceptual"),
        "meta": res.get("meta"),
        "file_stats": res.get("file_stats"),
        "exiftool_tag_count": exiftool_tag_count,
        "exiftool": exiftool_lite if exiftool_lite else None,
        "attachment": saved_photo,
    }
    # Store the analysis output and non-sensitive request metadata, never the base64 payload.
    try:
        save_run(
            "photo-search",
            {
                "filename": safe_filename or "",
                "geocode": geocode_enabled,
                "exiftool": exiftool_enabled,
                "attachment_id": saved_photo.get("id") if saved_photo else None,
                "image_sha256": saved_photo.get("sha256") if saved_photo else None,
            },
            response_data,
            investigation_id=list_investigations().get("active_id"),
        )
    except Exception:
        app.logger.exception("Photo EXIF result could not be saved to run history")
    return jsonify(response_data)


@app.route("/api/exif/strip", methods=["POST"])
def api_photo_exif_strip():
    """Скачать изображение без EXIF/XMP/ICC. Body: { imageBase64 }."""
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "imageBase64 обязателен"}), 400
    try:
        import base64
        import io
        from PIL import Image

        # data URL -> raw base64
        s = str(image_b64).strip()
        if s.startswith("data:"):
            comma = s.find(",")
            if comma != -1:
                s = s[comma + 1 :]
        raw = base64.b64decode(s, validate=False)
        with Image.open(io.BytesIO(raw)) as img:
            img.load()
            fmt = (img.format or "PNG").upper()
            # сохраняем “чисто”, без info/exif
            out = io.BytesIO()
            save_fmt = "JPEG" if fmt in {"JPG", "JPEG"} else ("PNG" if fmt == "PNG" else "PNG")
            if save_fmt == "JPEG":
                rgb = img.convert("RGB")
                rgb.save(out, format="JPEG", quality=92, optimize=True)
                mime = "image/jpeg"
                fname = "clean.jpg"
            else:
                img.save(out, format="PNG", optimize=True)
                mime = "image/png"
                fname = "clean.png"
        out.seek(0)
        return send_file(out, mimetype=mime, as_attachment=True, download_name=fname)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/exif/exiftool/json", methods=["POST"])
def api_photo_exif_exiftool_json():
    """
    Полный дамп ExifTool (record) для страницы Фото.
    Body: { imageBase64, exiftool?: bool, geocode?: bool, filename?: str }
    """
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "imageBase64 обязателен"}), 400

    exiftool_enabled = data.get("exiftool")
    exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
    geocode_enabled = data.get("geocode") is not False

    raw_fn = data.get("filename") or data.get("name") or ""
    safe_filename = None
    if isinstance(raw_fn, str):
        base = raw_fn.strip().replace("\\", "/").split("/")[-1]
        if base and ".." not in base and "\x00" not in base:
            safe_filename = base[:240]

    res = run_tool(
        "photo-search",
        {
            "image_base64": image_b64,
            "geocode": geocode_enabled,
            "exiftool": exiftool_enabled,
            "filename": safe_filename,
        },
    )
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "EXIF ошибка"}), 400

    et_full = res.get("exiftool")
    if not isinstance(et_full, dict) or et_full.get("skipped") or et_full.get("error"):
        return jsonify({"success": False, "error": (et_full or {}).get("error") or "ExifTool недоступен"}), 400

    record = et_full.get("record") if isinstance(et_full.get("record"), dict) else None
    if record is None:
        return jsonify({"success": False, "error": "ExifTool record отсутствует"}), 400

    return jsonify(
        {
            "success": True,
            "tag_count": et_full.get("tag_count") or len(record),
            "record_truncated": bool(et_full.get("record_truncated")),
            "record": record,
        }
    )


@app.route("/api/exif/exiftool/txt", methods=["POST"])
def api_photo_exif_exiftool_txt():
    """
    Скачать форматированный текст ExifTool для страницы Фото.
    Body: { imageBase64, exiftool?: bool, geocode?: bool, filename?: str }
    """
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "imageBase64 обязателен"}), 400

    exiftool_enabled = data.get("exiftool")
    exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
    geocode_enabled = data.get("geocode") is not False

    raw_fn = data.get("filename") or data.get("name") or ""
    safe_filename = None
    if isinstance(raw_fn, str):
        base = raw_fn.strip().replace("\\", "/").split("/")[-1]
        if base and ".." not in base and "\x00" not in base:
            safe_filename = base[:240]

    res = run_tool(
        "photo-search",
        {
            "image_base64": image_b64,
            "geocode": geocode_enabled,
            "exiftool": exiftool_enabled,
            "filename": safe_filename,
        },
    )
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "EXIF ошибка"}), 400

    et_full = res.get("exiftool")
    if not isinstance(et_full, dict) or et_full.get("skipped") or et_full.get("error"):
        return jsonify({"success": False, "error": (et_full or {}).get("error") or "ExifTool недоступен"}), 400

    txt = (et_full.get("formatted_text") or "").strip()
    if not txt:
        # fallback: минимальный вывод из record
        rec = et_full.get("record") if isinstance(et_full.get("record"), dict) else {}
        lines = []
        for k, v in rec.items():
            try:
                if isinstance(v, dict) and "val" in v:
                    vv = v.get("val")
                elif isinstance(v, dict) and "value" in v:
                    vv = v.get("value")
                else:
                    vv = v
            except Exception:
                vv = v
            lines.append(f"{k}: {vv}")
        txt = "\n".join(lines) or "Метаданные не найдены."

    fname = "exiftool.txt"
    if safe_filename:
        stem = safe_filename.rsplit(".", 1)[0]
        if stem:
            fname = f"{stem}.exiftool.txt"

    from flask import Response  # noqa: PLC0415

    resp = Response(txt, mimetype="text/plain; charset=utf-8")
    resp.headers["Content-Disposition"] = f'attachment; filename="{fname}"'
    return resp


@app.route("/api/reverse-search", methods=["POST"])
def api_photo_reverse_search():
    """Генерирует ссылки на reverse image search. Body: { imageUrl }."""
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or "").strip()
    if not image_url:
        return jsonify({"success": False, "error": "imageUrl обязателен"}), 400
    q = quote(image_url, safe="")
    links = {
        "googleImages": f"https://lens.google.com/uploadbyurl?url={q}",
        "yandexImages": f"https://yandex.ru/images/search?rpt=imageview&url={q}",
        "bingVisual": f"https://www.bing.com/images/search?q=imgurl:{q}&view=detailv2&iss=sbi",
        "tineye": f"https://tineye.com/search?url={q}",
        "baidu": f"https://image.baidu.com/n/pc_search?queryImageUrl={q}",
    }
    return jsonify({"success": True, "links": links})


@app.route("/api/search", methods=["POST"])
def api_photo_web_search():
    """Заглушка под websearch на странице Фото. Body: { queries: string[] }."""
    # В проекте нет серверного веб-поиска под этот формат; возвращаем корректный JSON.
    data = request.get_json(silent=True) or {}
    queries = data.get("queries") or []
    if not isinstance(queries, list):
        return jsonify({"success": False, "error": "queries must be list"}), 400
    return jsonify({"success": True, "results": [{"query": str(q), "results": []} for q in queries[:10]]})


@app.route("/api/export-report", methods=["POST"])
def api_photo_export_report():
    """Экспорт отчёта для страницы Фото (минимальный Markdown)."""
    data = request.get_json(silent=True) or {}
    results = data.get("results") or {}
    search_results = data.get("searchResults") or []
    image_url = (data.get("imageUrl") or "").strip()

    # Минимальный отчёт, без сложной логики.
    lines = ["# OSINT Фото — отчёт", ""]
    if image_url:
        lines += [f"**Image URL**: {image_url}", ""]
    if isinstance(results, dict) and results:
        lines += ["## Результаты", ""]
        for k in sorted(results.keys()):
            v = results.get(k)
            try:
                preview = json.dumps(v, ensure_ascii=False, indent=2)[:4000]
            except Exception:
                preview = str(v)[:4000]
            lines += [f"### {k}", "", "```json", preview, "```", ""]
    if isinstance(search_results, list) and search_results:
        lines += ["## Web search", "", "```json", json.dumps(search_results, ensure_ascii=False, indent=2)[:4000], "```", ""]
    return jsonify({"success": True, "report": "\n".join(lines)})


# AI/VLM endpoints в текущем проекте не реализованы — отдаём JSON, чтобы фронт не падал на HTML.
@app.route("/api/analyze", methods=["POST"])
def api_photo_analyze():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "analysis", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify({"success": True, "analysis": res.get("analysis") or "", "provider": res.get("provider")})


@app.route("/api/deep-analysis", methods=["POST"])
def api_photo_deep():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "deep", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/face", methods=["POST"])
def api_photo_face():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "face", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/threat", methods=["POST"])
def api_photo_threat():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "threat", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/object-inventory", methods=["POST"])
def api_photo_inventory():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "inventory", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/geolocate", methods=["POST"])
def api_photo_geolocate():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "geolocate", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/ocr", methods=["POST"])
def api_photo_ocr():
    # Офлайн OCR (Tesseract). Требует загруженный файл (base64).
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "OCR офлайн: передайте imageBase64 (файл), URL пока не поддерживается."}), 400
    lang = (data.get("lang") or "eng+rus").strip()
    res = run_tool("photo-ocr", {"image_base64": image_b64, "lang": lang})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "OCR ошибка"}), 400
    return jsonify(res)


@app.route("/api/qr-barcode", methods=["POST"])
def api_photo_qr():
    # Офлайн QR/штрихкоды (pyzbar/zbar). Требует загруженный файл (base64).
    data = request.get_json(silent=True) or {}
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    if not image_b64:
        return jsonify({"success": False, "error": "QR офлайн: передайте imageBase64 (файл), URL пока не поддерживается."}), 400
    res = run_tool("photo-qr", {"image_base64": image_b64})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "QR ошибка"}), 400
    return jsonify(res)


@app.route("/api/brand-logo", methods=["POST"])
def api_photo_brand():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "brand", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/vehicle", methods=["POST"])
def api_photo_vehicle():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "vehicle", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/cultural", methods=["POST"])
def api_photo_cultural():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "cultural", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/social-search", methods=["POST"])
def api_photo_social():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "social", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/architecture", methods=["POST"])
def api_photo_architecture():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "architecture", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/vegetation", methods=["POST"])
def api_photo_vegetation():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "vegetation", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/timestamp", methods=["POST"])
def api_photo_timestamp():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "timestamp", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/weather", methods=["POST"])
def api_photo_weather():
    data = request.get_json(silent=True) or {}
    image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
    image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
    img = image_url or (str(image_b64).strip() or "")
    if not img:
        return jsonify({"success": False, "error": "Нужно передать imageUrl или imageBase64."}), 400
    res = run_tool("photo-ai", {"task": "weather", "image_url": img})
    if not res.get("success"):
        return jsonify({"success": False, "error": res.get("error") or "AI ошибка"}), 400
    return jsonify(res)


@app.route("/api/ui/host-os")
def api_host_os():
    """ОС и ядро машины, на которой запущен backend (как `uname`)."""
    try:
        u = platform.uname()
        return jsonify(
            {
                "system": u.system,
                "release": u.release,
                "version": u.version,
                "machine": u.machine,
                "node": u.node,
            }
        )
    except OSError as e:
        return jsonify({"error": str(e)}), 500


@app.route("/css/tool-bundle/<tool_id>.css")
def tool_css_bundle(tool_id: str):
    """Один CSS на вкладку: общая база + стили инструмента (без цепочки link в HTML)."""
    if tool_id not in BUNDLE_TOOL_IDS:
        return Response("/* unknown tool bundle */\n", status=404, mimetype="text/css; charset=utf-8")
    try:
        body = build_tool_css_bundle(
            static_root=app.static_folder,
            tool_id=tool_id,
        )
    except OSError as e:
        return Response(f"/* bundle error: {e} */\n", status=500, mimetype="text/css; charset=utf-8")
    return Response(
        body,
        mimetype="text/css; charset=utf-8",
        headers={"Cache-Control": "public, max-age=120"},
    )


# Страница-ловушка для захвата ввода в формах (Form Grabber)
@app.route("/grab/<token>")
def grab_page(token):
    html = get_grab_page_html(token)
    return Response(html, mimetype="text/html; charset=utf-8")



# --- API ---


@app.route("/modules/ip-rdap/", methods=["GET"])
def ip_rdap_module_page():
    """Serve the canonical IP/RDAP module frontend without stale browser caching."""
    response = send_from_directory(_IP_RDAP_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/modules/ip-rdap/<path:filename>", methods=["GET"])
def ip_rdap_module_assets(filename):
    """Serve IP/RDAP assets without stale browser caching."""
    response = send_from_directory(_IP_RDAP_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/modules/nmap/", methods=["GET"])
def nmap_module_page():
    response = send_from_directory(_NMAP_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/nmap/<path:filename>", methods=["GET"])
def nmap_module_assets(filename):
    response = send_from_directory(_NMAP_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/intelligence-center/", methods=["GET"])
def intelligence_center_module_page():
    response = send_from_directory(_INTELLIGENCE_CENTER_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/intelligence-center/<path:filename>", methods=["GET"])
def intelligence_center_module_assets(filename):
    return send_from_directory(_INTELLIGENCE_CENTER_FRONTEND_DIR, filename)


@app.route("/api/intelligence/findings", methods=["GET", "POST"])
def api_intelligence_findings():
    """Unified findings API, scoped to the active investigation."""
    active_id = list_investigations().get("active_id")
    if not active_id:
        return jsonify({"error": "Нет активного расследования."}), 404
    try:
        if request.method == "GET":
            return jsonify(list_findings(
                active_id,
                module_id=request.args.get("module_id"),
                category=request.args.get("category"),
                query=request.args.get("q"),
                limit=request.args.get("limit", 200),
            ))
        data = request.get_json(silent=True) or {}
        finding = save_finding(data, active_id)
        graph_result = None
        entity_type = finding.get("entity_type")
        if entity_type:
            node_id = f"{entity_type}:{uuid.uuid4().hex[:24]}"
            graph_result = merge_graph_data({
                "nodes": [{
                    "id": node_id,
                    "type": entity_type,
                    "label": finding.get("entity_label") or finding["value"],
                    "details": finding.get("summary") or finding["title"],
                    "provenance": {
                        "source": finding.get("source_name") or finding["module_id"],
                        "tool_id": finding["module_id"],
                        "source_url": finding.get("source_url"),
                        "observed_at": finding.get("observed_at"),
                        "confidence": finding.get("confidence"),
                        "evidence": finding.get("summary") or finding["title"],
                    },
                }],
                "edges": [],
            }, active_id)
        return jsonify({"finding": finding, "graph": graph_result}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/graph/cross-investigation", methods=["GET"])
def api_graph_cross_investigation():
    """Read-only list of entities shared by multiple investigations."""
    return jsonify(get_cross_investigation_entities(request.args.get("limit", 500)))


@app.route("/api/graph/conflicts", methods=["GET"])
def api_relationship_graph_conflicts():
    """Return competing source assertions for review in the active investigation."""
    active_id = list_investigations().get("active_id")
    if not active_id:
        return jsonify({"items": [], "count": 0, "error": "Нет активного расследования."}), 404
    findings = list_findings(active_id, limit=500).get("items", [])
    items = detect_finding_conflicts(findings)
    return jsonify({"items": items, "count": len(items), "investigation_id": active_id})


@app.route("/api/intelligence/findings/<finding_id>", methods=["DELETE"])
def api_intelligence_finding_item(finding_id):
    active_id = list_investigations().get("active_id")
    if not active_id:
        return jsonify({"error": "Нет активного расследования."}), 404
    try:
        return jsonify(delete_finding(finding_id, active_id))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/source-reports", methods=["GET", "POST"])
def api_source_reports():
    """Privacy-minimised source report metadata, independent of investigations."""
    try:
        if request.method == "GET":
            return jsonify(list_source_reports(request.args.get("limit", 100)))
        report = create_source_report(request.get_json(silent=True) or {})
        return jsonify({"report": report}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/assistant-imports", methods=["GET", "POST"])
def api_assistant_imports():
    """Local-only inbox for JSON packages prepared in ChatGPT."""
    origin = request.headers.get("Origin")
    if request.remote_addr not in {"127.0.0.1", "::1"} or (origin and urlparse(origin).netloc != request.host):
        return jsonify({"error": "Импорт доступен только из локальной панели на этом компьютере."}), 403
    try:
        if request.method == "GET":
            return jsonify(list_assistant_imports(request.args.get("limit", 100)))
        if request.content_length and request.content_length > 2_100_000:
            return jsonify({"error": "Размер пакета превышает 2 МБ."}), 413
        package = request.get_json(silent=True)
        imported = create_assistant_import(package)
        auto = {"created": 0, "merged": 0, "conflicts": [], "skipped": 0}
        for index, record in enumerate(package.get("records") or []):
            data = record.get("data") if isinstance(record, dict) else {}
            candidate = extract_structured_contact(data)
            if not candidate:
                auto["skipped"] += 1
                continue
            try:
                result = upsert_imported_person(candidate, "JSON · " + str(package.get("title") or "ChatGPT") + " · запись " + str(index + 1))
                auto["created" if result["created"] else "merged"] += 1
            except ValueError as exc:
                auto["conflicts"].append({"record": index + 1, "name": candidate.get("full_name"), "reason": str(exc)})
        return jsonify({"success": True, "import": imported, "auto_import": auto}), 200 if imported.get("duplicate") else 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Assistant import failed")
        return jsonify({"error": "Не удалось сохранить пакет импорта."}), 500


@app.route("/api/assistant-imports/pdf", methods=["POST"])
def api_assistant_import_pdf():
    """Extract selectable text from a user-supplied PDF into the local import inbox."""
    origin = request.headers.get("Origin")
    if request.remote_addr not in {"127.0.0.1", "::1"} or (origin and urlparse(origin).netloc != request.host):
        return jsonify({"error": "PDF-импорт доступен только из локальной панели."}), 403
    upload = request.files.get("file")
    if not upload or not upload.filename:
        return jsonify({"error": "Выбери PDF-файл."}), 400
    filename = os.path.basename(upload.filename).replace("\\", "_")[:180]
    if not filename.lower().endswith(".pdf"):
        return jsonify({"error": "Ожидается файл с расширением .pdf."}), 400
    raw = upload.read(10 * 1024 * 1024 + 1)
    if len(raw) > 10 * 1024 * 1024:
        return jsonify({"error": "PDF превышает ограничение 10 МБ."}), 413
    if not raw.startswith(b"%PDF-"):
        return jsonify({"error": "Файл не похож на корректный PDF."}), 400
    try:
        import fitz
        document = fitz.open(stream=raw, filetype="pdf")
        if document.page_count < 1 or document.page_count > 300:
            document.close()
            return jsonify({"error": "В PDF должно быть от 1 до 300 страниц."}), 400
        records = []
        auto_candidates = []
        extracted_chars = 0
        page_results = extract_pdf_pages(document, fitz)
        for page_result in page_results["pages"]:
            page_number = page_result["page"]
            page_text = page_result["text"]
            if not page_text:
                continue
            for candidate in extract_contact_candidates(page_text):
                candidate["_page"] = page_number
                auto_candidates.append(candidate)
            # Keep chunks small enough for review and preserve their page references.
            for offset in range(0, len(page_text), 12000):
                chunk = page_text[offset:offset + 12000]
                extracted_chars += len(chunk)
                if extracted_chars > 1_800_000:
                    document.close()
                    return jsonify({"error": "Извлечённый текст превышает 1,8 МБ. Раздели PDF на части."}), 413
                records.append({
                    "category": "pdf_text",
                    "page": page_number,
                    "chunk": offset // 12000 + 1,
                    "data": {"text": chunk, "extraction": "ocr" if page_result["ocr"] else "text"},
                    "source": filename,
                })
        page_count = document.page_count
        document.close()
        if not records:
            detail = page_results.get("ocr_error") or "В PDF не удалось извлечь текст."
            if page_results.get("ocr_skipped_limit"):
                detail += " Достигнут лимит OCR: не более 40 сканированных страниц за один импорт."
            return jsonify({"error": detail, "ocr_attempted_pages": page_results["ocr_attempted"],
                            "ocr_failed_pages": page_results["ocr_failed"],
                            "ocr_skipped_pages": page_results["ocr_skipped_limit"]}), 422
        package = {
            "format": "osint-assistant-import",
            "version": 1,
            "source_format": "pdf",
            "source": filename,
            "title": "PDF · " + filename,
            "records": records,
        }
        imported = create_assistant_import(package)
        auto = {
            "created": 0, "merged": 0, "conflicts": [], "skipped": 0,
            "candidates_found": len(auto_candidates),
            "pages_with_candidates": len({item.get("_page") for item in auto_candidates}),
        }
        for candidate in auto_candidates:
            page = candidate.pop("_page", None)
            try:
                result = upsert_imported_person(candidate, "PDF · " + filename + ((" · страница " + str(page)) if page else ""))
                auto["created" if result["created"] else "merged"] += 1
            except ValueError as exc:
                auto["conflicts"].append({"name": candidate.get("full_name"), "page": page, "reason": str(exc)})
        return jsonify({
            "success": True,
            "import": imported,
            "auto_import": auto,
            "pages_total": page_count,
            "pages_with_text": len({item["page"] for item in records}),
            "pages_with_ocr": page_results["ocr_pages"],
            "ocr_attempted_pages": page_results["ocr_attempted"],
            "ocr_failed_pages": page_results["ocr_failed"],
            "ocr_skipped_pages": page_results["ocr_skipped_limit"],
            "ocr_error": page_results.get("ocr_error"),
            "extracted_characters": extracted_chars,
        }), 200 if imported.get("duplicate") else 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Assistant PDF import failed")
        return jsonify({"error": "Не удалось прочитать PDF. Проверь файл и попробуй ещё раз."}), 500


@app.route("/api/assistant-imports/<import_id>", methods=["GET", "POST"])
def api_assistant_import_detail(import_id):
    origin = request.headers.get("Origin")
    if request.remote_addr not in {"127.0.0.1", "::1"} or (origin and urlparse(origin).netloc != request.host):
        return jsonify({"error": "Локальный доступ запрещён."}), 403
    item = get_assistant_import(import_id)
    if not item:
        return jsonify({"error": "Пакет импорта не найден."}), 404
    if request.method == "GET":
        return jsonify(item)
    try:
        payload = request.get_json(silent=True) or {}
        records = item.get("records") or []
        if payload.get("action") == "process_all":
            candidates = []
            for record_index, record in enumerate(records):
                data = record.get("data") if isinstance(record, dict) else {}
                candidate = extract_structured_contact(data)
                if not candidate:
                    text_value = data.get("text") if isinstance(data, dict) else ""
                    for extracted in extract_contact_candidates(text_value):
                        candidates.append((record_index, record, extracted))
                else:
                    candidates.append((record_index, record, candidate))
            result = {
                "created": 0, "merged": 0, "conflicts": [],
                "skipped": max(0, len(records) - len(candidates)),
                "candidates_found": len(candidates),
            }
            for record_index, record, candidate in candidates:
                page = record.get("page") if isinstance(record, dict) else None
                note = "Архив ChatGPT · " + str(item.get("title") or item.get("source") or "пакет") + " · запись " + str(record_index + 1)
                if page:
                    note += " · страница " + str(page)
                try:
                    saved = upsert_imported_person(candidate, note)
                    result["created" if saved["created"] else "merged"] += 1
                except ValueError as exc:
                    result["conflicts"].append({"record": record_index + 1, "name": candidate.get("full_name"), "reason": str(exc)})
            return jsonify({"success": True, "auto_import": result}), 200
        try:
            record_index = int(payload.get("record_index"))
        except (TypeError, ValueError):
            return jsonify({"error": "Не указан номер записи импорта."}), 400
        if record_index < 0 or record_index >= len(records):
            return jsonify({"error": "Запись импорта не найдена."}), 404
        record = records[record_index]
        data = record.get("data") if isinstance(record, dict) else {}
        candidate = extract_structured_contact(data if isinstance(data, dict) else {})
        if not candidate:
            text_value = data.get("text") if isinstance(data, dict) else ""
            candidate = next(iter(extract_contact_candidates(text_value)), None)
        if not candidate:
            return jsonify({"error": "Не удалось автоматически извлечь контакт. У записи должны быть ФИО и хотя бы телефон, email, адрес или дата рождения."}), 400
        if payload.get("full_name"):
            candidate["full_name"] = str(payload.get("full_name")).strip()[:180]
        page = record.get("page") if isinstance(record, dict) else None
        note = "Архив ChatGPT · " + str(item.get("title") or item.get("source") or "пакет")
        if page:
            note += " · страница " + str(page)
        saved = upsert_imported_person(candidate, note)
        return jsonify({"success": True, **saved}), 200 if saved["merged"] else 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Could not process assistant import")
        return jsonify({"error": "Не удалось обработать импорт."}), 500


@app.route("/api/data-center/reindex", methods=["POST"])
def api_data_center_reindex():
    if request.remote_addr not in {"127.0.0.1", "::1"}:
        return jsonify({"error": "Локальный доступ запрещён."}), 403
    try:
        from db.document_indexer import index_pending_attachments
        result = index_pending_attachments(limit=500)
        result["errors"] = sum(1 for item in result["results"] if item.get("status") == "error")
        return jsonify({"success": True, **result})
    except Exception:
        app.logger.exception("Admin database reindex failed")
        return jsonify({"error": "Не удалось запустить индексацию файлов."}), 500

@app.route("/api/data-center/backup", methods=["GET"])
def api_data_center_backup():
    if request.remote_addr not in {"127.0.0.1", "::1"}:
        return jsonify({"error": "Локальный доступ запрещён."}), 403
    temp_db = None
    temp_zip = None
    try:
        db_handle = tempfile.NamedTemporaryFile(prefix="osint-panel-backup-", suffix=".sqlite3", delete=False)
        temp_db = db_handle.name
        db_handle.close()
        zip_handle = tempfile.NamedTemporaryFile(prefix="osint-panel-archive-", suffix=".zip", delete=False)
        temp_zip = zip_handle.name
        zip_handle.close()

        source = sqlite3.connect(DB_PATH)
        destination = sqlite3.connect(temp_db)
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        ensure_storage_dirs()
        storage_roots = [("uploads", UPLOADS_DIR)]
        storage_roots.extend(
            (f"legacy/evidence_files_{index}", path)
            for index, path in enumerate(LEGACY_EVIDENCE_DIRS, start=1)
        )
        storage_roots.append(("legacy/people_uploads", LEGACY_PEOPLE_UPLOADS_DIR))
        with zipfile.ZipFile(temp_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(temp_db, "database/osint_panel.db")
            for archive_prefix, storage_root in storage_roots:
                if not os.path.isdir(storage_root):
                    continue
                for root, _, files in os.walk(storage_root):
                    for filename in files:
                        full_path = os.path.join(root, filename)
                        if os.path.isfile(full_path):
                            relative = os.path.relpath(full_path, storage_root)
                            archive.write(full_path, os.path.join(archive_prefix, relative))

        os.unlink(temp_db)
        temp_db = None
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_path = BACKUPS_DIR / f"osint_panel_full_backup_{stamp}.zip"
        shutil.move(temp_zip, str(backup_path))
        temp_zip = None
        return send_file(
            str(backup_path), as_attachment=True,
            download_name=backup_path.name,
            mimetype="application/zip",
        )
    except Exception:
        for path in (temp_db, temp_zip):
            if path and os.path.exists(path):
                os.unlink(path)
        app.logger.exception("Data Center full backup failed")
        return jsonify({"error": "Не удалось создать полную резервную копию."}), 500

@app.route("/api/data-center/overview", methods=["GET"])
def api_data_center_overview():
    """Read-only aggregate statistics for the local OSINT database."""
    try:
        known_tables = (
            "runs", "investigations", "intelligence_findings",
            "investigation_evidence", "graph_snapshots", "investigation_notes", "data_attachments",
            "people", "person_identifiers", "person_relationships", "person_sources",
            "person_extra_phones", "person_records", "person_media", "person_tag_catalog",
            "person_tags", "person_social_profiles", "person_aliases", "person_reminders",
            "person_audit_log", "person_search_presets", "people_migrations",
        )
        investigations = list_investigations()
        cases = investigations.get("items", [])
        list_attachments(investigations.get("active_id"))  # Ensure attachment metadata table exists.
        with get_db() as conn:
            existing = {
                row["name"] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            counts = {}
            for table in known_tables:
                if table in existing:
                    # Table names come only from the fixed allowlist above.
                    counts[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                else:
                    counts[table] = 0
        counts["investigations"] = len(cases)
        graph_nodes = sum(int(item.get("node_count") or 0) for item in cases)
        graph_edges = sum(int(item.get("edge_count") or 0) for item in cases)
        try:
            database_bytes = os.path.getsize(DB_PATH)
        except OSError:
            database_bytes = 0

        return jsonify({
            "success": True,
            "database": {
                "engine": "SQLite",
                "path": "data/osint_panel.db",
                "size_bytes": database_bytes,
            },
            "counts": {
                "runs": counts["runs"],
                "investigations": counts["investigations"],
                "findings": counts["intelligence_findings"],
                "evidence": counts["investigation_evidence"],
                "attachments": counts["data_attachments"],
                "graph_snapshots": counts["graph_snapshots"],
                "notes": counts["investigation_notes"],
                "people": counts["people"],
                "person_identifiers": counts["person_identifiers"],
                "person_relationships": counts["person_relationships"],
                "person_sources": counts["person_sources"],
                "person_records": counts["person_records"],
                "person_media": counts["person_media"],
                "person_social_profiles": counts["person_social_profiles"],
                "person_aliases": counts["person_aliases"],
                "person_reminders": counts["person_reminders"],
                "graph_nodes": graph_nodes,
                "graph_edges": graph_edges,
            },
            "active_investigation_id": investigations.get("active_id"),
            "active_investigation": next(
                (item for item in cases if item.get("id") == investigations.get("active_id")),
                None,
            ),
            "investigations": cases,
        })
    except Exception:
        app.logger.exception("Data Center overview failed")
        return jsonify({"success": False, "error": "Не удалось получить статистику базы данных."}), 500



@app.route("/api/data-center/health", methods=["GET"])
def api_data_center_health():
    """Local storage diagnostics for the Data Center UI."""
    if request.remote_addr not in {"127.0.0.1", "::1"}:
        return jsonify({"error": "Проверка хранилища доступна только локально."}), 403
    try:
        with get_db() as conn:
            integrity = conn.execute("PRAGMA quick_check").fetchone()[0]
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            total_rows = 0
            for row in tables:
                table = '"' + row["name"].replace('"', '""') + '"'
                total_rows += int(conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])
        file_count = 0
        file_bytes = 0
        storage_roots = [UPLOADS_DIR, *LEGACY_EVIDENCE_DIRS, LEGACY_PEOPLE_UPLOADS_DIR]
        seen_files = set()
        for storage_root in storage_roots:
            if not os.path.isdir(storage_root):
                continue
            for root, _, files in os.walk(storage_root):
                for filename in files:
                    path = os.path.realpath(os.path.join(root, filename))
                    if path in seen_files:
                        continue
                    seen_files.add(path)
                    try:
                        if os.path.isfile(path):
                            file_count += 1
                            file_bytes += os.path.getsize(path)
                    except OSError:
                        continue
        return jsonify({
            "success": True,
            "integrity": integrity,
            "table_count": len(tables),
            "record_count": total_rows,
            "database_size_bytes": os.path.getsize(DB_PATH) if os.path.isfile(DB_PATH) else 0,
            "database_path": str(DB_PATH),
            "uploads_path": str(UPLOADS_DIR),
            "backups_path": str(BACKUPS_DIR),
            "evidence_file_count": file_count,
            "evidence_size_bytes": file_bytes,
        })
    except Exception:
        app.logger.exception("Data Center storage health check failed")
        return jsonify({"success": False, "error": "Не удалось проверить локальное хранилище."}), 500

@app.route("/api/data-center/findings", methods=["GET"])
def api_data_center_findings():
    """List normalized findings across all investigations."""
    try:
        return jsonify(list_all_findings(limit=request.args.get("limit", 500)))
    except Exception:
        app.logger.exception("Data Center findings list failed")
        return jsonify({"success": False, "error": "Не удалось получить все находки."}), 500


@app.route("/api/data-center/search", methods=["GET"])
def api_data_center_search():
    """Search the complete local archive, not only the currently loaded page."""
    query = request.args.get("q", "")
    try:
        return jsonify(search_data_center(query, limit=request.args.get("limit", 100)))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        app.logger.exception("Data Center global search failed")
        return jsonify({"success": False, "error": "Не удалось выполнить поиск по базе данных."}), 500


@app.route("/api/data-center/attachments", methods=["GET", "POST"])
def api_data_center_attachments():
    """List or upload local source files in the shared Data Center."""
    if request.method == "GET":
        return jsonify(list_attachments(
            None,
            limit=request.args.get("limit", 500),
        ))
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"success": False, "error": "Выбери файл для загрузки."}), 400
    content = uploaded.stream.read(MAX_FILE_BYTES + 1)
    try:
        item = save_attachment_bytes(
            content,
            uploaded.filename,
            investigation_id=None,
            source_tool=request.form.get("source_tool", "manual-upload"),
        )
        return jsonify({"success": True, "attachment": item}), 201
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        app.logger.exception("Data Center attachment upload failed")
        return jsonify({"success": False, "error": "Не удалось сохранить файл."}), 500


@app.route("/api/data-center/attachments/bulk-delete", methods=["POST"])
def api_data_center_attachments_bulk_delete():
    """Delete a user-selected batch of local evidence files."""
    payload = request.get_json(silent=True) or {}
    ids = payload.get("ids")
    if not isinstance(ids, list) or not ids:
        return jsonify({"success": False, "error": "Не выбраны файлы для удаления."}), 400
    if len(ids) > 500:
        return jsonify({"success": False, "error": "За один раз можно удалить не более 500 файлов."}), 400
    deleted, errors = [], []
    for attachment_id in dict.fromkeys(str(value) for value in ids):
        try:
            delete_attachment(attachment_id)
            deleted.append(attachment_id)
        except ValueError as exc:
            errors.append({"id": attachment_id, "error": str(exc)})
    return jsonify({"success": not errors, "deleted_count": len(deleted), "deleted_ids": deleted, "errors": errors}), (207 if errors else 200)


@app.route("/api/data-center/attachments/<attachment_id>/download", methods=["GET"])
def api_data_center_attachment_download(attachment_id):
    try:
        item = get_attachment(attachment_id)
        media_type = item.get("media_type") or "application/octet-stream"
        return send_file(
            item["path"],
            mimetype=media_type,
            as_attachment=not media_type.startswith("image/"),
            download_name=item.get("original_name") or "evidence",
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/people/media/<int:media_id>/download", methods=["GET"])
def api_people_media_download(media_id):
    """Serve migrated attachments or read-only legacy PeopleDB uploads."""
    with get_db() as conn:
        row = conn.execute(
            """SELECT m.person_id, m.attachment_id, m.media_type, m.original_name,
                      m.caption, m.created_at, p.legacy_id
               FROM person_media m LEFT JOIN people p ON p.id=m.person_id
               WHERE m.id = ?""",
            (media_id,),
        ).fetchone()
    if not row:
        return jsonify({"error": "Медиафайл не найден."}), 404

    attachment_id = str(row["attachment_id"] or "").strip()
    if attachment_id:
        try:
            item = get_attachment(attachment_id)
            media_type = item.get("media_type") or "application/octet-stream"
            return send_file(
                item["path"],
                mimetype=media_type,
                as_attachment=not (
                    media_type.startswith("image/")
                    or media_type.startswith("video/")
                    or media_type.startswith("audio/")
                ),
                download_name=item.get("original_name") or "evidence",
            )
        except ValueError:
            # A legacy import may reference a missing attachment; use its untouched source copy.
            pass

    filename = os.path.basename(str(row["original_name"] or "").replace("\\", "/")).strip()
    if not filename or filename in {".", ".."}:
        return jsonify({"error": "У медиафайла нет имени исходного файла."}), 404

    media_kind = str(row["media_type"] or "").strip().lower()
    if media_kind == "avatar":
        folders = ("avatars", "photos")
    elif media_kind == "video":
        folders = ("video",)
    elif media_kind in {"voice", "audio"}:
        folders = ("voice",)
    else:
        folders = ("photos", "avatars")

    # Check the canonical uploads folder first, then untouched legacy PeopleDB files.
    storage_roots = [
        (os.path.realpath(UPLOADS_DIR), folders),
        (os.path.realpath(LEGACY_PEOPLE_UPLOADS_DIR), folders),
        *[
            (os.path.realpath(root), folders)
            for root in LEGACY_EVIDENCE_DIRS
        ],
    ]
    for storage_root, folder_names in storage_roots:
        candidates = [os.path.join(storage_root, folder, filename) for folder in folder_names]
        candidates.append(os.path.join(storage_root, filename))
        for candidate in candidates:
            resolved = os.path.realpath(candidate)
            if os.path.commonpath((storage_root, resolved)) != storage_root or not os.path.isfile(resolved):
                continue
            guessed_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            return send_file(
                resolved,
                mimetype=guessed_type,
                as_attachment=not (
                    guessed_type.startswith("image/")
                    or guessed_type.startswith("video/")
                    or guessed_type.startswith("audio/")
                ),
                download_name=filename,
            )
    # A profile upload may already exist in Data Center under a generated
    # storage ID even when the legacy media row has no attachment_id. Reuse it
    # only when there is exactly one PeopleDB-origin attachment with this name.
    with get_db() as conn:
        has_attachments_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='data_attachments'"
        ).fetchone()
        attachment_rows = conn.execute(
            """SELECT id FROM data_attachments
               WHERE lower(original_name)=lower(?)
                 AND source_tool IN (
                   'people-database',
                   'people-database-migration',
                   'people-database-avatar-migration'
                 )""",
            (str(row["original_name"] or ""),),
        ).fetchall() if has_attachments_table else []
    if len(attachment_rows) == 1:
        try:
            item = get_attachment(attachment_rows[0]["id"])
            media_type = item.get("media_type") or "application/octet-stream"
            return send_file(
                item["path"],
                mimetype=media_type,
                as_attachment=not (
                    media_type.startswith("image/")
                    or media_type.startswith("video/")
                    or media_type.startswith("audio/")
                ),
                download_name=item.get("original_name") or filename,
            )
        except ValueError:
            pass

    # Search only known upload roots, including nested folders from older releases.
    # A basename is served only when exactly one physical file matches globally.
    local_recovery_path = find_unique_person_media_file(filename, media_kind)
    if local_recovery_path and local_recovery_path.is_file():
        guessed_type = mimetypes.guess_type(local_recovery_path.name)[0] or "application/octet-stream"
        return send_file(
            str(local_recovery_path),
            mimetype=guessed_type,
            as_attachment=not (
                guessed_type.startswith("image/")
                or guessed_type.startswith("video/")
                or guessed_type.startswith("audio/")
            ),
            download_name=filename,
        )

    # Read-only lookup in a source database that still contains the legacy media row.
    legacy_path = find_legacy_person_media_file(
        row["legacy_id"], row["original_name"], row["media_type"],
        row["caption"], row["created_at"],
    )
    if legacy_path and legacy_path.is_file():
        guessed_type = mimetypes.guess_type(legacy_path.name)[0] or "application/octet-stream"
        return send_file(
            str(legacy_path),
            mimetype=guessed_type,
            as_attachment=not (
                guessed_type.startswith("image/")
                or guessed_type.startswith("video/")
                or guessed_type.startswith("audio/")
            ),
            download_name=os.path.basename(str(row["original_name"] or legacy_path.name).replace("\\", "/")),
        )
    # Search full backups using the archived profile/media/attachment relationship.
    # This does not extract, overwrite, or delete any live user files.
    backup_recovery = find_person_media_backup_file(
        row["legacy_id"], row["original_name"], row["media_type"],
        row["caption"], row["created_at"],
    )
    if backup_recovery:
        backup_bytes, backup_name = backup_recovery
        guessed_type = mimetypes.guess_type(backup_name)[0] or "application/octet-stream"
        return send_file(
            io.BytesIO(backup_bytes),
            mimetype=guessed_type,
            as_attachment=not (
                guessed_type.startswith("image/")
                or guessed_type.startswith("video/")
                or guessed_type.startswith("audio/")
            ),
            download_name=filename,
        )

    diagnostics = inspect_legacy_person_media_source(row["legacy_id"], row["original_name"])
    return jsonify({
        "error": "Файл не найден. Диагностика показывает, на каком этапе отсутствует связь со старым хранилищем.",
        "diagnostics": diagnostics,
    }), 404


@app.route("/api/data-center/attachments/<attachment_id>", methods=["DELETE"])
def api_data_center_attachment_delete(attachment_id):
    try:
        return jsonify(delete_attachment(attachment_id))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/modules/people-database/", methods=["GET"])
def people_database_module_page():
    response = send_from_directory(_PEOPLE_DATABASE_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/people-database/profile/", methods=["GET"])
def people_database_profile_page():
    response = send_from_directory(_PEOPLE_DATABASE_FRONTEND_DIR, "profile.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/people-database/<path:filename>", methods=["GET"])
def people_database_module_assets(filename):
    response = send_from_directory(_PEOPLE_DATABASE_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


def _people_request_investigation_id():
    """People Database is global; legacy investigation IDs are metadata only."""
    return None


@app.route("/api/people/migration-status", methods=["GET"])
def api_people_migration_status():
    with get_db() as conn:
        row = conn.execute(
            "SELECT completed_at, stats_json FROM people_migrations WHERE migration_key='people-db-v1'"
        ).fetchone()
    if not row:
        return jsonify({"status": "pending"})
    stats = json.loads(row["stats_json"])
    # Keep the legacy investigation ID as metadata; opening People Database
    # must not switch the active graph workspace.
    return jsonify({"status": "migrated", "completed_at": row["completed_at"], "stats": stats})


@app.route("/api/people/migrate", methods=["POST"])
def api_people_migrate():
    """Run the legacy PeopleDB import on demand on the local installation."""
    try:
        result = migrate_legacy_people_db()
        status = result.get("status")
        if status == "source-not-found":
            return jsonify({"status": status, "error": "Старая база не найдена по пути БАЗА ЛЮДЕЙ/data/people.db."}), 404
        if status == "error":
            return jsonify(result), 500
        return jsonify(result)
    except Exception as exc:
        app.logger.exception("Manual PeopleDB migration failed; source data was not deleted.")
        return jsonify({"status": "error", "error": str(exc)}), 500


@app.route("/api/people/export", methods=["GET"])
def api_people_export():
    people = list_people(None, limit=500)
    detailed = [get_person(person["id"], None) for person in people]
    export_format = request.args.get("format", "json").lower()
    if export_format == "csv":
        output = io.StringIO()
        fields = ["id", "full_name", "birth_date", "age", "phone", "email", "operator",
                  "address", "region", "city", "country", "bank", "notes"]
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for person in detailed:
            writer.writerow(person or {})
        response = Response("\\ufeff" + output.getvalue(), mimetype="text/csv; charset=utf-8")
        response.headers["Content-Disposition"] = 'attachment; filename="people-intelligence.csv"'
        return response
    response = jsonify({"exported_at": datetime.now(timezone.utc).isoformat(),
                        "count": len(detailed), "items": detailed})
    response.headers["Content-Disposition"] = 'attachment; filename="people-intelligence.json"'
    return response


@app.route("/api/people/search-presets", methods=["GET", "POST"])
def api_people_search_presets():
    active_id = _people_request_investigation_id()
    if request.method == "GET":
        with get_db() as conn:
            rows = conn.execute(
                """SELECT * FROM person_search_presets ORDER BY name"""
            ).fetchall()
        return jsonify({"items": [dict(row) for row in rows]})
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip()[:100]
    query = str(payload.get("search") or "").strip()[:180]
    if not name or not query:
        return jsonify({"error": "Укажите название и поисковый запрос."}), 400
    with get_db() as conn:
        preset_id = conn.execute(
            """INSERT INTO person_search_presets
               (name, search, sort, tag_id, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (name, query, str(payload.get("sort") or "updated")[:30],
             payload.get("tag_id"), datetime.now(timezone.utc).isoformat(timespec="seconds")),
        ).lastrowid
    return jsonify({"success": True, "id": preset_id}), 201


@app.route("/api/people/search-presets/<int:preset_id>", methods=["DELETE"])
def api_people_search_preset_delete(preset_id):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM person_search_presets WHERE id=?", (preset_id,))
    return jsonify({"success": bool(cur.rowcount)})


@app.route("/api/people/duplicates", methods=["GET"])
def api_people_duplicates():
    from db.people_tools import find_people_duplicates
    return jsonify({"items": find_people_duplicates(None)})


@app.route("/api/people/merge", methods=["POST"])
def api_people_merge():
    from db.people_tools import merge_people_profiles
    payload = request.get_json(silent=True) or {}
    try:
        result = merge_people_profiles(payload.get("source_id"), payload.get("target_id"), None)
        return jsonify(result)
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("People profile merge failed")
        return jsonify({"error": "Не удалось объединить профили."}), 500


@app.route("/api/people/relationship-suggestions", methods=["GET"])
def api_people_relationship_suggestions():
    from db.people_tools import suggest_people_relationships
    return jsonify({"items": suggest_people_relationships(None)})


@app.route("/api/people/analytics", methods=["GET"])
def api_people_analytics():
    from db.people_tools import get_people_analytics
    return jsonify(get_people_analytics(None))


@app.route("/api/people/import-json", methods=["POST"])
def api_people_import_json():
    """Import one structured JSON profile and its source records."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Ожидается JSON-объект одного профиля."}), 400
    profile = payload.get("profile", payload)
    if not isinstance(profile, dict):
        return jsonify({"error": "В JSON отсутствуют данные профиля."}), 400
    records = profile.get("records", [])
    if records is None:
        records = []
    if not isinstance(records, list) or len(records) > 100:
        return jsonify({"error": "Поле records должно быть списком не более чем из 100 записей."}), 400
    try:
        person_id = create_person(profile, None)
        inserted = 0
        with get_db() as conn:
            for record in records:
                if not isinstance(record, dict):
                    continue
                record_text = str(record.get("text") or "").strip()[:10000]
                if not record_text:
                    continue
                conn.execute(
                    """INSERT INTO person_records
                       (person_id, text, record_date, record_time, category, raw_text, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (person_id, record_text,
                     str(record.get("record_date") or "")[:20],
                     str(record.get("record_time") or "")[:20],
                     str(record.get("category") or "info")[:40],
                     str(record.get("raw_text") or record_text)[:10000],
                     datetime.now(timezone.utc).isoformat(timespec="seconds")),
                )
                inserted += 1
        return jsonify({"success": True, "person_id": person_id, "records_added": inserted}), 201
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("Structured People Database JSON import failed")
        return jsonify({"error": "Не удалось импортировать JSON-профиль."}), 500


@app.route("/api/people/import/preview", methods=["POST"])
def api_people_import_preview():
    from db.people_import import preview_people_import
    payload = request.get_json(silent=True) or {}
    try:
        return jsonify(preview_people_import(payload.get("text", ""), None))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("People text import preview failed")
        return jsonify({"error": "Не удалось разобрать импортируемый текст."}), 500


@app.route("/api/people/import", methods=["POST"])
def api_people_import_commit():
    from db.people_import import commit_people_import
    payload = request.get_json(silent=True) or {}
    try:
        stats = commit_people_import(payload.get("items"), None)
        return jsonify({"success": True, "stats": stats})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("People text import failed")
        return jsonify({"error": "Не удалось сохранить импортируемые данные."}), 500


@app.route("/api/people/by-phone", methods=["GET"])
def api_people_by_phone():
    """Find exact phone matches in the local People Database."""
    scope_all = True
    active_id = None
    digits = re.sub(r"[^0-9]", "", str(request.args.get("phone") or ""))
    if not 7 <= len(digits) <= 15:
        return jsonify({"error": "Введите номер длиной от 7 до 15 цифр."}), 400
    try:
        matches = find_people_by_phone(
            digits,
            investigation_id=active_id,
            scope_all=scope_all,
            limit=100,
        )
        # Attach a deliberately limited graph projection from the existing
        # People Database dossier. Do not expose documents, exact addresses,
        # reminders, media, or other sensitive dossier fields to the graph.
        for item in matches:
            profile = get_person(int(item["id"]), None) or {}
            identifiers = profile.get("identifiers") or []
            item["graph_profile"] = {
                "city": str(profile.get("city") or "")[:120],
                "region": str(profile.get("region") or "")[:120],
                "country": str(profile.get("country") or "")[:120],
                "email": str(profile.get("email") or "")[:180],
                "operator": str(profile.get("operator") or "")[:120],
                "extra_phones": [
                    {"phone": str(row.get("phone") or "")[:80], "label": str(row.get("label") or "")[:80]}
                    for row in (profile.get("extra_phones") or [])[:30]
                ],
                "identifiers": [
                    {"kind": str(row.get("kind") or "")[:40], "value": str(row.get("value") or "")[:180]}
                    for row in identifiers
                    if str(row.get("kind") or "").lower() in {"phone", "email", "username"}
                ][:50],
                "social_profiles": [
                    {"id": int(row.get("id") or 0), "platform": str(row.get("platform") or "")[:40],
                     "title": str(row.get("title") or "")[:180], "url": str(row.get("url") or "")[:1000]}
                    for row in (profile.get("social_profiles") or [])[:50]
                ],
                "aliases": [str(row.get("alias") or "")[:180] for row in (profile.get("aliases") or [])[:30]],
                "relationships": [
                    {"person_id": int((row.get("related_person_id") if row.get("direction") == "outgoing" else row.get("person_id")) or 0),
                     "name": str(row.get("related_name") or "")[:180],
                     "type": str(row.get("relationship_type") or "Связь")[:100],
                     "confidence": str(row.get("confidence") or "unverified")[:30],
                     "direction": str(row.get("direction") or "outgoing")[:20]}
                    for row in (profile.get("relationships") or [])[:50]
                ],
                "source_count": len(profile.get("sources") or []),
                "record_count": len(profile.get("records") or []),
            }
        return jsonify({
            "items": matches,
            "count": len(matches),
            "scope": "all" if scope_all else "active",
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("People Database exact phone lookup failed")
        return jsonify({"error": "Не удалось выполнить поиск по локальной базе людей. Проверьте журнал сервера."}), 500

@app.route("/api/people", methods=["GET", "POST"])
def api_people_collection():
    scope_all = True
    active_id = None
    if request.method == "GET":
        requested_limit = None if request.args.get("all") == "1" else request.args.get("limit", 200)
        return jsonify({"items": list_people(active_id, request.args.get("q", ""), requested_limit, request.args.get("sort", "updated")),
                        "scope": "all" if scope_all else "active"})
    try:
        person_id = create_person(request.get_json(silent=True) or {}, active_id)
        return jsonify({"success": True, "person": get_person(person_id, active_id)}), 201
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/people/<int:person_id>", methods=["GET", "PATCH", "DELETE"])
def api_people_item(person_id):
    if request.method == "GET":
        person = get_person(person_id, None)
        return (jsonify(person), 200) if person else (jsonify({"error": "Профиль не найден."}), 404)
    if request.method == "PATCH":
        try:
            person = update_person(person_id, request.get_json(silent=True) or {}, None)
            return (jsonify({"success": True, "person": person}), 200) if person else (jsonify({"error": "Профиль не найден."}), 404)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    return jsonify({"success": delete_person(person_id, None)})



def _people_child_payload(payload, allowed):
    result = {}
    for key, limit in allowed.items():
        if key not in payload:
            continue
        value = str(payload.get(key) or "").strip()[:limit]
        if key == "source_url" and value:
            parsed = urlparse(value)
            value = value if parsed.scheme.lower() in ("http", "https") and parsed.netloc else ""
        result[key] = value
    return result


@app.route("/api/people/<int:person_id>/addresses", methods=["POST"])
def api_people_address_create(person_id):
    payload = request.get_json(silent=True) or {}
    data = _people_child_payload(payload, {
        "address": 1500, "data_period": 80, "source_name": 180,
        "source_year": 40, "source_note": 3000, "source_url": 1500
    })
    is_most_supported = 1 if payload.get("is_most_supported") else 0
    if not data.get("address"):
        return jsonify({"error": "Укажите адрес."}), 400
    try:
        mentions = max(0, min(1000000, int(payload.get("mentions", 1) or 0)))
        source_mentions = max(0, min(1000000, int(payload.get("source_mentions", 0) or 0)))
    except (TypeError, ValueError):
        return jsonify({"error": "Количество упоминаний должно быть целым числом."}), 400
    data["mentions"] = mentions
    data["source_mentions"] = source_mentions
    with get_db() as conn:
        if not conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone():
            return jsonify({"error": "Профиль не найден."}), 404
        cur = conn.execute(
            """INSERT INTO person_addresses
               (person_id, address, data_period, mentions, is_most_supported, source_name, source_year,
                source_mentions, source_note, source_url, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (person_id, data.get("address", ""), data.get("data_period", ""),
             mentions, is_most_supported, data.get("source_name", ""), data.get("source_year", ""),
             source_mentions, data.get("source_note", ""), data.get("source_url", ""),
             datetime.now(timezone.utc).isoformat(timespec="seconds"),
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        address_id = cur.lastrowid
        _audit_person_change(conn, person_id, "address_added", {},
                             {"address_id": address_id, **data})
    return jsonify({"success": True, "address_id": address_id}), 201


@app.route("/api/people/addresses/<int:address_id>", methods=["PATCH", "DELETE"])
def api_people_address_item(address_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM person_addresses WHERE id=?", (address_id,)).fetchone()
        if not row:
            return jsonify({"error": "Адрес не найден."}), 404
        old_value = dict(row)
        if request.method == "DELETE":
            # Explicit cleanup also works when SQLite foreign-key enforcement is disabled.
            conn.execute("DELETE FROM person_address_sources WHERE address_id=?", (address_id,))
            conn.execute("DELETE FROM person_addresses WHERE id=?", (address_id,))
            _audit_person_change(conn, old_value["person_id"], "address_deleted", old_value, {})
            return jsonify({"success": True})
        payload = request.get_json(silent=True) or {}
        data = _people_child_payload(payload, {
            "address": 1500, "data_period": 80, "source_name": 180,
            "source_year": 40, "source_note": 3000, "source_url": 1500
        })
        if "address" in data and not data["address"]:
            return jsonify({"error": "Адрес не может быть пустым."}), 400
        if "is_most_supported" in payload:
            data["is_most_supported"] = 1 if payload.get("is_most_supported") else 0
        for key in ("mentions", "source_mentions"):
            if key in payload:
                try:
                    data[key] = max(0, min(1000000, int(payload.get(key) or 0)))
                except (TypeError, ValueError):
                    return jsonify({"error": "Количество упоминаний должно быть целым числом."}), 400
        if data:
            assignments = [f"{key}=?" for key in data]
            values = list(data.values())
            assignments.append("updated_at=?")
            values.append(datetime.now(timezone.utc).isoformat(timespec="seconds"))
            values.append(address_id)
            conn.execute("UPDATE person_addresses SET " + ", ".join(assignments) + " WHERE id=?", values)
            new_value = dict(conn.execute("SELECT * FROM person_addresses WHERE id=?", (address_id,)).fetchone())
            if old_value != new_value:
                _audit_person_change(conn, old_value["person_id"], "address_updated", old_value, new_value)
    return jsonify({"success": True})



@app.route("/api/people/addresses/<int:address_id>/sources", methods=["POST"])
def api_people_address_source_create(address_id):
    payload = request.get_json(silent=True) or {}
    data = _people_child_payload(payload, {
        "source_name": 180, "source_year": 40, "source_note": 3000, "source_url": 1500
    })
    if not data.get("source_name"):
        return jsonify({"error": "Укажите название источника."}), 400
    try:
        mentions = max(0, min(1000000, int(payload.get("mentions", 0) or 0)))
    except (TypeError, ValueError):
        return jsonify({"error": "Количество упоминаний должно быть целым числом."}), 400
    with get_db() as conn:
        address = conn.execute("SELECT * FROM person_addresses WHERE id=?", (address_id,)).fetchone()
        if not address:
            return jsonify({"error": "Адрес не найден."}), 404
        cur = conn.execute(
            """INSERT INTO person_address_sources
               (person_id, address_id, source_name, source_year, mentions, source_note, source_url)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (address["person_id"], address_id, data["source_name"], data.get("source_year", ""),
             mentions, data.get("source_note", ""), data.get("source_url", "")),
        )
        source_id = cur.lastrowid
        _audit_person_change(conn, address["person_id"], "address_source_added", {},
                             {"address_id": address_id, "source_id": source_id, **data, "mentions": mentions})
    return jsonify({"success": True, "source_id": source_id}), 201


@app.route("/api/people/address-sources/<int:source_id>", methods=["PATCH", "DELETE"])
def api_people_address_source_item(source_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM person_address_sources WHERE id=?", (source_id,)).fetchone()
        if not row:
            return jsonify({"error": "Источник адреса не найден."}), 404
        old_value = dict(row)
        if request.method == "DELETE":
            conn.execute("DELETE FROM person_address_sources WHERE id=?", (source_id,))
            _audit_person_change(conn, old_value["person_id"], "address_source_deleted", old_value, {})
            return jsonify({"success": True})
        payload = request.get_json(silent=True) or {}
        data = _people_child_payload(payload, {
            "source_name": 180, "source_year": 40, "source_note": 3000, "source_url": 1500
        })
        if "source_name" in data and not data["source_name"]:
            return jsonify({"error": "Название источника не может быть пустым."}), 400
        if "mentions" in payload:
            try:
                data["mentions"] = max(0, min(1000000, int(payload.get("mentions") or 0)))
            except (TypeError, ValueError):
                return jsonify({"error": "Количество упоминаний должно быть целым числом."}), 400
        if data:
            assignments = [f"{key}=?" for key in data]
            values = list(data.values())
            assignments.append("updated_at=?")
            values.append(datetime.now(timezone.utc).isoformat(timespec="seconds"))
            values.append(source_id)
            conn.execute("UPDATE person_address_sources SET " + ", ".join(assignments) + " WHERE id=?", values)
            new_value = dict(conn.execute("SELECT * FROM person_address_sources WHERE id=?", (source_id,)).fetchone())
            if old_value != new_value:
                _audit_person_change(conn, old_value["person_id"], "address_source_updated", old_value, new_value)
    return jsonify({"success": True})


_PERSON_DOCUMENT_FIELDS = {
    "source_name": 180, "source_year": 40, "document_type": 180,
    "series_number": 180, "issue_date": 80, "event_date": 80,
    "information_received_at": 100, "full_name": 180, "birth_date": 40,
    "snils": 80, "participant_role": 240, "place_of_birth": 180,
    "citizenship": 120, "passport_number": 120, "issuing_authority": 300,
    "registered_address": 1500, "event_type": 180, "source_url": 1500,
    "notes": 5000
}


@app.route("/api/people/<int:person_id>/documents", methods=["POST"])
def api_people_document_create(person_id):
    payload = request.get_json(silent=True) or {}
    data = _people_child_payload(payload, _PERSON_DOCUMENT_FIELDS)
    confidence = str(payload.get("confidence") or "unverified").strip().lower()
    if confidence not in ("confirmed", "probable", "unverified"):
        confidence = "unverified"
    if not any(data.values()):
        return jsonify({"error": "Заполни хотя бы одно поле документа или источника."}), 400
    data["confidence"] = confidence
    with get_db() as conn:
        if not conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone():
            return jsonify({"error": "Профиль не найден."}), 404
        columns = ["person_id", *data.keys(), "created_at", "updated_at"]
        values = [person_id, *data.values(),
                  datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  datetime.now(timezone.utc).isoformat(timespec="seconds")]
        placeholders = ", ".join("?" for _ in columns)
        cur = conn.execute(
            f"INSERT INTO person_documents ({', '.join(columns)}) VALUES ({placeholders})",
            values,
        )
        document_id = cur.lastrowid
        _audit_person_change(conn, person_id, "document_added", {},
                             {"document_id": document_id, **data})
    return jsonify({"success": True, "document_id": document_id}), 201


@app.route("/api/people/documents/<int:document_id>", methods=["PATCH", "DELETE"])
def api_people_document_item(document_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM person_documents WHERE id=?", (document_id,)).fetchone()
        if not row:
            return jsonify({"error": "Документ или запись источника не найдены."}), 404
        old_value = dict(row)
        if request.method == "DELETE":
            conn.execute("DELETE FROM person_documents WHERE id=?", (document_id,))
            _audit_person_change(conn, old_value["person_id"], "document_deleted", old_value, {})
            return jsonify({"success": True})
        payload = request.get_json(silent=True) or {}
        data = _people_child_payload(payload, _PERSON_DOCUMENT_FIELDS)
        if "confidence" in payload:
            confidence = str(payload.get("confidence") or "unverified").strip().lower()
            data["confidence"] = confidence if confidence in ("confirmed", "probable", "unverified") else "unverified"
        if data:
            assignments = [f"{key}=?" for key in data]
            values = list(data.values())
            assignments.append("updated_at=?")
            values.append(datetime.now(timezone.utc).isoformat(timespec="seconds"))
            values.append(document_id)
            conn.execute("UPDATE person_documents SET " + ", ".join(assignments) + " WHERE id=?", values)
            new_value = dict(conn.execute("SELECT * FROM person_documents WHERE id=?", (document_id,)).fetchone())
            if old_value != new_value:
                _audit_person_change(conn, old_value["person_id"], "document_updated", old_value, new_value)
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/records", methods=["POST"])
def api_people_record_create(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    record_text = str(payload.get("text") or "").strip()
    if not record_text:
        return jsonify({"error": "Текст записи не может быть пустым."}), 400
    if len(record_text) > 10000:
        return jsonify({"error": "Максимальная длина записи — 10 000 символов."}), 400
    with get_db() as conn:
        person = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not person:
            return jsonify({"error": "Профиль не найден в базе людей."}), 404
        cur = conn.execute(
            """INSERT INTO person_records
               (person_id, text, record_date, record_time, category, raw_text, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (person_id, record_text, str(payload.get("record_date") or "")[:20],
             str(payload.get("record_time") or "")[:20], str(payload.get("category") or "info")[:40],
             str(payload.get("raw_text") or record_text)[:10000],
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        )
        record_id = cur.lastrowid
        _audit_person_change(conn, person_id, "record_added", {},
                             {"record_id": record_id, "text": record_text,
                              "record_date": str(payload.get("record_date") or "")[:20],
                              "record_time": str(payload.get("record_time") or "")[:20],
                              "category": str(payload.get("category") or "info")[:40]})
    return jsonify({"success": True, "record_id": record_id}), 201


@app.route("/api/people/records/<int:record_id>", methods=["PATCH", "DELETE"])
def api_people_record_item(record_id):
    active_id = _people_request_investigation_id()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM person_records WHERE id=?", (record_id,)).fetchone()
        if not row:
            return jsonify({"error": "Запись не найдена."}), 404
        if request.method == "DELETE":
            old_record = dict(row)
            conn.execute("DELETE FROM person_records WHERE id=?", (record_id,))
            _audit_person_change(conn, old_record["person_id"], "record_deleted", old_record, {})
            return jsonify({"success": True})
        old_record = dict(row)
        payload = request.get_json(silent=True) or {}
        allowed = {"text": 10000, "record_date": 20, "record_time": 20,
                   "category": 40, "raw_text": 10000}
        fields, values = [], []
        for key, limit in allowed.items():
            if key in payload:
                value = str(payload[key] or "").strip()[:limit]
                if key == "text" and not value:
                    return jsonify({"error": "Текст записи не может быть пустым."}), 400
                fields.append(f"{key}=?")
                values.append(value)
        if fields:
            conn.execute("UPDATE person_records SET " + ", ".join(fields) + " WHERE id=?",
                         (*values, record_id))
            new_record = dict(conn.execute("SELECT * FROM person_records WHERE id=?", (record_id,)).fetchone())
            if old_record != new_record:
                _audit_person_change(conn, old_record["person_id"], "record_updated", old_record, new_record)
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/media", methods=["POST"])
def api_people_media_upload(person_id):
    person = get_person(person_id, None)
    if not person:
        return jsonify({"error": "Профиль не найден в базе людей."}), 404
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Выберите файл."}), 400
    content = uploaded.stream.read(100 * 1024 * 1024 + 1)
    try:
        # All files linked to a person are stored in the shared data center.
        attachment_scope_id = None
        attachment = save_attachment_bytes(
            content, uploaded.filename, investigation_id=attachment_scope_id,
            source_tool="people-database", allow_large=True,
        )
        with get_db() as conn:
            duplicate = conn.execute(
                """SELECT m.id, m.original_name FROM person_media m
                   JOIN data_attachments a ON a.id=m.attachment_id
                   WHERE m.person_id=? AND a.sha256=? LIMIT 1""",
                (person_id, attachment["sha256"]),
            ).fetchone()
            if duplicate:
                return jsonify({"success": True, "duplicate": True,
                                "message": "Этот файл уже прикреплён к профилю.",
                                "existing_media_id": duplicate["id"],
                                "existing_name": duplicate["original_name"]}), 200
            cur = conn.execute(
                """INSERT INTO person_media
                   (person_id, attachment_id, media_type, original_name, caption, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (person_id, attachment["id"], attachment["media_type"],
                 attachment["original_name"], str(request.form.get("caption") or "")[:1000],
                 datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            media_id = cur.lastrowid
        return jsonify({"success": True, "media_id": media_id, "attachment": attachment}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        app.logger.exception("People media upload failed")
        return jsonify({"error": "Не удалось сохранить вложение."}), 500


@app.route("/api/people/media/<int:media_id>", methods=["DELETE"])
def api_people_media_delete(media_id):
    with get_db() as conn:
        row = conn.execute("SELECT id, person_id FROM person_media WHERE id=?", (media_id,)).fetchone()
        if not row:
            return jsonify({"error": "Вложение не найдено."}), 404
        # Clear the avatar reference before unlinking its media row.
        conn.execute(
            "UPDATE people SET avatar='', updated_at=datetime('now') WHERE id=? AND avatar=?",
            (row["person_id"], str(media_id))
        )
        # The original file remains in Data Center; this only unlinks it from the person.
        conn.execute("DELETE FROM person_media WHERE id=?", (media_id,))
    return jsonify({"success": True})


@app.route("/api/people/tags", methods=["GET"])
def api_people_tags_list():
    with get_db() as conn:
        rows = conn.execute(
            """SELECT t.*, COUNT(DISTINCT pt.person_id) AS people_count
               FROM person_tag_catalog t
               LEFT JOIN person_tags pt ON pt.tag_id=t.id
               GROUP BY t.id ORDER BY t.name"""
        ).fetchall()
    return jsonify({"items": [dict(row) for row in rows]})


@app.route("/api/people/<int:person_id>/tags", methods=["POST"])
def api_people_tag_assign(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip()[:80]
    if not name:
        return jsonify({"error": "Укажите название тега."}), 400
    with get_db() as conn:
        person = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not person:
            return jsonify({"error": "Профиль не найден."}), 404
        tag = conn.execute("SELECT id FROM person_tag_catalog WHERE name=? COLLATE NOCASE", (name,)).fetchone()
        if tag:
            tag_id = tag["id"]
        else:
            color = str(payload.get("color") or "#3b82f6")[:20]
            tag_id = conn.execute(
                "INSERT INTO person_tag_catalog (name, color, created_at) VALUES (?, ?, ?)",
                (name, color, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            ).lastrowid
        conn.execute("INSERT OR IGNORE INTO person_tags (person_id, tag_id) VALUES (?, ?)", (person_id, tag_id))
    return jsonify({"success": True, "tag_id": tag_id}), 201


@app.route("/api/people/<int:person_id>/tags/<int:tag_id>", methods=["DELETE"])
def api_people_tag_remove(person_id, tag_id):
    active_id = _people_request_investigation_id()
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not exists:
            return jsonify({"error": "Профиль не найден."}), 404
        conn.execute("DELETE FROM person_tags WHERE person_id=? AND tag_id=?", (person_id, tag_id))
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/phones", methods=["POST"])
def api_people_phone_add(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    submitted = str(payload.get("phone") or "").strip()[:80]
    digits = re.sub(r"\D", "", submitted)
    if len(digits) < 7:
        return jsonify({"error": "Укажите корректный телефон."}), 400
    canonical = ("+" + digits) if 11 <= len(digits) <= 15 else re.sub(r"[^0-9+]", "", submitted)
    normalized = digits
    label = str(payload.get("label") or "")[:80]
    with get_db() as conn:
        person = conn.execute("SELECT id, phone FROM people WHERE id=?", (person_id,)).fetchone()
        if not person:
            return jsonify({"error": "Профиль не найден."}), 404

        # A phone number is unique across people in the global database.
        # Return the conflicting profile instead of silently creating a duplicate.
        other_phone_rows = conn.execute(
            """SELECT p.id, p.full_name, p.phone AS phone_value FROM people p
               WHERE p.id<>? AND COALESCE(p.phone, '')<>''
               UNION ALL
               SELECT p.id, p.full_name, i.value FROM person_identifiers i
               JOIN people p ON p.id=i.person_id
               WHERE p.id<>? AND lower(i.kind)='phone'
               UNION ALL
               SELECT p.id, p.full_name, ep.phone FROM person_extra_phones ep
               JOIN people p ON p.id=ep.person_id WHERE p.id<>?""",
            (person_id, person_id, person_id),
        ).fetchall()
        for other in other_phone_rows:
            if re.sub(r"\D", "", str(other["phone_value"] or "")) == normalized:
                return jsonify({
                    "error": "Этот номер уже сохранён у другого профиля.",
                    "duplicate": {"person_id": int(other["id"]), "full_name": other["full_name"]},
                }), 409

        already_saved = re.sub(r"\D", "", str(person["phone"] or "")) == normalized
        for row in conn.execute(
            "SELECT value, normalized_value FROM person_identifiers WHERE person_id=? AND lower(kind)='phone'",
            (person_id,)
        ).fetchall():
            if re.sub(r"\D", "", str(row["normalized_value"] or row["value"] or "")) == normalized:
                already_saved = True
                break

        if not already_saved:
            for row in conn.execute(
                "SELECT phone FROM person_extra_phones WHERE person_id=?",
                (person_id,)
            ).fetchall():
                if re.sub(r"\D", "", str(row["phone"] or "")) == normalized:
                    already_saved = True
                    break

        if not already_saved:
            conn.execute(
                """INSERT OR IGNORE INTO person_identifiers
                   (person_id, kind, value, normalized_value, confidence)
                   VALUES (?, 'phone', ?, ?, 'unverified')""",
                (person_id, canonical, normalized)
            )
            conn.execute(
                "INSERT OR IGNORE INTO person_extra_phones (person_id, phone, label, created_at) VALUES (?, ?, ?, ?)",
                (person_id, canonical, label, datetime.now(timezone.utc).isoformat(timespec="seconds"))
            )
            _audit_person_change(conn, person_id, "phone_added", {}, {"phone": canonical, "label": label})

    return jsonify({"success": True, "phone": canonical, "already_exists": already_saved}), (200 if already_saved else 201)


@app.route("/api/people/<int:person_id>/aliases", methods=["POST"])
def api_people_alias_add(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    alias = str(payload.get("alias") or "").strip()[:180]
    if not alias:
        return jsonify({"error": "Укажите псевдоним."}), 400
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not exists:
            return jsonify({"error": "Профиль не найден."}), 404
        conn.execute("INSERT INTO person_aliases (person_id, alias, source, created_at) VALUES (?, ?, ?, ?)",
                     (person_id, alias, str(payload.get("source") or "manual")[:180],
                      datetime.now(timezone.utc).isoformat(timespec="seconds")))
        conn.execute(
            """INSERT OR IGNORE INTO person_identifiers
               (person_id, kind, value, normalized_value, confidence)
               VALUES (?, 'username', ?, ?, 'unverified')""", (person_id, alias, alias.casefold())
        )
        _audit_person_change(conn, person_id, "alias_added", {}, {"alias": alias})
    return jsonify({"success": True}), 201


@app.route("/api/people/aliases/<int:alias_id>", methods=["PATCH", "DELETE"])
def api_people_alias_item(alias_id):
    """Изменяет или удаляет псевдоним по его ID в общей базе людей."""
    active_id = _people_request_investigation_id()
    with get_db() as conn:
        row = conn.execute(
            """SELECT a.id, a.person_id, a.alias
               FROM person_aliases a
               WHERE a.id=?""",
            (alias_id,),
        ).fetchone()
        if not row:
            return jsonify({"error": "Псевдоним не найден."}), 404
        old_alias = str(row["alias"] or "").strip()
        if request.method == "DELETE":
            conn.execute("DELETE FROM person_aliases WHERE id=?", (alias_id,))
            _audit_person_change(conn, row["person_id"], "alias_deleted", {"alias": old_alias}, {})
            still_used = conn.execute(
                """SELECT 1 FROM person_aliases
                   WHERE person_id=? AND lower(alias)=lower(?) LIMIT 1""",
                (row["person_id"], old_alias),
            ).fetchone()
            if not still_used:
                conn.execute(
                    """DELETE FROM person_identifiers
                       WHERE person_id=? AND lower(kind)='username' AND lower(value)=lower(?)""",
                    (row["person_id"], old_alias),
                )
            return jsonify({"success": True})
        payload = request.get_json(silent=True) or {}
        if "alias" not in payload:
            return jsonify({"error": "Укажите новый псевдоним."}), 400
        new_alias = str(payload.get("alias") or "").strip()[:180]
        if not new_alias:
            return jsonify({"error": "Псевдоним не может быть пустым."}), 400
        conn.execute("UPDATE person_aliases SET alias=? WHERE id=?", (new_alias, alias_id))
        if old_alias != new_alias:
            _audit_person_change(conn, row["person_id"], "alias_updated", {"alias": old_alias}, {"alias": new_alias})
        if old_alias.casefold() != new_alias.casefold():
            still_used = conn.execute(
                """SELECT 1 FROM person_aliases
                   WHERE person_id=? AND lower(alias)=lower(?) LIMIT 1""",
                (row["person_id"], old_alias),
            ).fetchone()
            if not still_used:
                conn.execute(
                    """DELETE FROM person_identifiers
                       WHERE person_id=? AND lower(kind)='username' AND lower(value)=lower(?)""",
                    (row["person_id"], old_alias),
                )
            conn.execute(
                """INSERT OR IGNORE INTO person_identifiers
                   (person_id, kind, value, normalized_value, confidence)
                   VALUES (?, 'username', ?, ?, 'unverified')""",
                (row["person_id"], new_alias, new_alias.casefold()),
            )
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/social", methods=["POST"])
def api_people_social_add(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    platform = str(payload.get("platform") or "").strip()[:40]
    url = str(payload.get("url") or "").strip()[:1500]
    title = str(payload.get("title") or "").strip()[:180]
    if not platform or not (url or title):
        return jsonify({"error": "Укажите платформу и ссылку или имя профиля."}), 400
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not exists:
            return jsonify({"error": "Профиль не найден."}), 404
        social_id = conn.execute(
            """INSERT INTO person_social_profiles
               (person_id, platform, title, url, extra, raw, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (person_id, platform, title, url, str(payload.get("extra") or "")[:500],
             str(payload.get("raw") or "")[:2000], datetime.now(timezone.utc).isoformat(timespec="seconds")),
        ).lastrowid
        _audit_person_change(conn, person_id, "social_added", {},
                             {"social_id": social_id, "platform": platform, "title": title,
                              "url": url, "extra": str(payload.get("extra") or "")[:500]})
    return jsonify({"success": True}), 201


@app.route("/api/people/<int:person_id>/reminders", methods=["POST"])
def api_people_reminder_add(person_id):
    active_id = _people_request_investigation_id()
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title") or "").strip()[:180]
    if not title:
        return jsonify({"error": "Укажите название напоминания."}), 400
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM people WHERE id=?", (person_id,)).fetchone()
        if not exists:
            return jsonify({"error": "Профиль не найден."}), 404
        reminder_id = conn.execute(
            """INSERT INTO person_reminders
               (person_id, reminder_type, reminder_date, reminder_time, title, notes, is_completed, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 0, ?)""",
            (person_id, str(payload.get("reminder_type") or "custom")[:40],
             str(payload.get("reminder_date") or "")[:20], str(payload.get("reminder_time") or "")[:20],
             title, str(payload.get("notes") or "")[:2000],
             datetime.now(timezone.utc).isoformat(timespec="seconds")),
        ).lastrowid
    return jsonify({"success": True, "reminder_id": reminder_id}), 201


@app.route("/api/people/reminders/<int:reminder_id>", methods=["PATCH", "DELETE"])
def api_people_reminder_item(reminder_id):
    active_id = _people_request_investigation_id()
    with get_db() as conn:
        row = conn.execute("SELECT id FROM person_reminders WHERE id=?", (reminder_id,)).fetchone()
        if not row:
            return jsonify({"error": "Напоминание не найдено."}), 404
        if request.method == "DELETE":
            conn.execute("DELETE FROM person_reminders WHERE id=?", (reminder_id,))
            return jsonify({"success": True})
        payload = request.get_json(silent=True) or {}
        allowed = {"title": 180, "reminder_date": 20, "reminder_time": 20,
                   "notes": 2000, "reminder_type": 40}
        fields, values = [], []
        for key, limit in allowed.items():
            if key in payload:
                fields.append(f"{key}=?")
                values.append(str(payload[key] or "").strip()[:limit])
        if "is_completed" in payload:
            fields.append("is_completed=?")
            values.append(int(bool(payload["is_completed"])))
        if fields:
            conn.execute("UPDATE person_reminders SET " + ", ".join(fields) + " WHERE id=?",
                         (*values, reminder_id))
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/confidence/<kind>/<int:item_id>", methods=["PATCH", "DELETE"])
def api_people_confidence_item(person_id, kind, item_id):
    if kind not in ("identifier", "source", "relationship"):
        return jsonify({"error": "Неизвестный тип элемента."}), 400
    payload = request.get_json(silent=True) or {}
    confidence = str(payload.get("confidence") or "").strip().lower()
    source_url = str(payload.get("source_url") or "").strip()[:1500]
    if request.method == "PATCH":
        if confidence not in ("confirmed", "probable", "unverified"):
            return jsonify({"error": "Недопустимый статус уверенности."}), 400
        if source_url and not re.match(r"^https?://", source_url, re.I):
            return jsonify({"error": "Ссылка должна начинаться с http:// или https://."}), 400
    table = {"identifier": "person_identifiers", "source": "person_sources",
             "relationship": "person_relationships"}[kind]
    with get_db() as conn:
        if kind == "relationship":
            row = conn.execute(
                "SELECT * FROM person_relationships WHERE id=? AND (person_id=? OR related_person_id=?)",
                (item_id, person_id, person_id)).fetchone()
        elif kind == "source":
            row = conn.execute(
                """SELECT s.id, s.source_type, s.source_note
                   FROM person_sources s
                   WHERE s.id=? AND s.person_id=?""",
                (item_id, person_id)).fetchone()
        else:
            row = conn.execute(
                "SELECT i.id FROM person_identifiers i WHERE i.id=? AND i.person_id=?",
                (item_id, person_id)).fetchone()
        if not row:
            return jsonify({"error": "Элемент не найден в профиле."}), 404
        if request.method == "DELETE":
            if kind == "relationship":
                old_relation = dict(row)
                conn.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
                for audit_person_id in {old_relation["person_id"], old_relation["related_person_id"]}:
                    _audit_person_change(conn, audit_person_id, "relationship_deleted", old_relation, {})
            else:
                conn.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
            return jsonify({"success": True})
        if kind == "relationship":
            old_relation = dict(row)
            conn.execute(f"UPDATE {table} SET confidence=?, source_url=? WHERE id=?",
                         (confidence, source_url, item_id))
            new_relation = dict(conn.execute("SELECT * FROM person_relationships WHERE id=?", (item_id,)).fetchone())
            if old_relation != new_relation:
                for audit_person_id in {old_relation["person_id"], old_relation["related_person_id"]}:
                    _audit_person_change(conn, audit_person_id, "relationship_updated", old_relation, new_relation)
        else:
            conn.execute(f"UPDATE {table} SET confidence=?, source_url=? WHERE id=?",
                         (confidence, source_url, item_id))
    return jsonify({"success": True, "confidence": confidence})


@app.route("/api/people/relationships/<int:relationship_id>", methods=["PATCH", "DELETE"])
def api_people_relationship_item(relationship_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM person_relationships WHERE id=?", (relationship_id,)).fetchone()
        if not row:
            return jsonify({"error": "Связь не найдена."}), 404
        if request.method == "DELETE":
            old_relation = dict(row)
            conn.execute("DELETE FROM person_relationships WHERE id=?", (relationship_id,))
            for audit_person_id in {old_relation["person_id"], old_relation["related_person_id"]}:
                _audit_person_change(conn, audit_person_id, "relationship_deleted", old_relation, {})
            return jsonify({"success": True})
        old_relation = dict(row)
        payload = request.get_json(silent=True) or {}
        relation = str(payload.get("relationship_type") or "Связь").strip()[:80]
        notes = str(payload.get("notes") or "").strip()[:2000]
        if not relation:
            return jsonify({"error": "Укажите тип связи."}), 400
        confidence = str(payload.get("confidence") or "unverified").strip().lower()
        if confidence not in ("confirmed", "probable", "unverified"):
            return jsonify({"error": "Недопустимый статус уверенности."}), 400
        source_url = str(payload.get("source_url") or "").strip()[:1500]
        if source_url and not re.match(r"^https?://", source_url, re.I):
            return jsonify({"error": "Ссылка должна начинаться с http:// или https://."}), 400
        conn.execute("UPDATE person_relationships SET relationship_type=?, notes=?, confidence=?, source_url=? WHERE id=?",
                     (relation, notes, confidence, source_url, relationship_id))
        new_relation = dict(conn.execute("SELECT * FROM person_relationships WHERE id=?", (relationship_id,)).fetchone())
        if old_relation != new_relation:
            for audit_person_id in {old_relation["person_id"], old_relation["related_person_id"]}:
                _audit_person_change(conn, audit_person_id, "relationship_updated", old_relation, new_relation)
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/relationships", methods=["POST"])
def api_people_relationships(person_id):
    try:
        relation_id = add_person_relationship(person_id, request.get_json(silent=True) or {}, None)
        return jsonify({"success": True, "relationship_id": relation_id}), 201
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/modules/person-intelligence/", methods=["GET"])
def person_intelligence_module_page():
    response = send_from_directory(_PERSON_INTELLIGENCE_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/person-intelligence/<path:filename>", methods=["GET"])
def person_intelligence_module_assets(filename):
    response = send_from_directory(_PERSON_INTELLIGENCE_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/phone-lookup/", methods=["GET"])
def phone_lookup_module_page():
    response = send_from_directory(_PHONE_LOOKUP_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/phone-lookup/<path:filename>", methods=["GET"])
def phone_lookup_module_assets(filename):
    response = send_from_directory(_PHONE_LOOKUP_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/api/modules", methods=["GET"])
def api_modules_list():
    """Return manifest diagnostics plus backend runtime loading status."""
    # Ensure the central registry has performed its one-time runtime load before
    # exposing runtime status in the diagnostics endpoint.
    get_all_tools()
    result = discover_modules(_PROJECT_ROOT)
    runtime_issues = get_runtime_module_issues()
    issue_by_module = {item["module_id"]: item for item in runtime_issues}
    for module in result["modules"]:
        if module["id"] in issue_by_module:
            module["runtime_ok"] = False
            module["issues"].append({
                "code": issue_by_module[module["id"]]["code"],
                "message": issue_by_module[module["id"]]["message"],
                "severity": "error",
            })
        elif module.get("status") == "integrated" and module.get("entrypoints", {}).get("backend_adapter"):
            module["runtime_ok"] = True
    result["runtime_issues"] = runtime_issues
    result["summary"]["runtime_errors"] = len(runtime_issues)
    return jsonify(result)


@app.route("/api/navigation", methods=["GET"])
def api_navigation_list():
    """Return manifest entries only when their canonical page route is registered."""
    registered_routes = {rule.rule for rule in app.url_map.iter_rules()}
    modules = [
        module for module in get_navigation_modules(_PROJECT_ROOT)
        if module["href"] in registered_routes
    ]
    return jsonify({"modules": modules})


@app.route("/api/tools", methods=["GET"])
def api_tools_list():
    """Список доступных инструментов."""
    return jsonify(get_all_tools())


@app.route("/api/investigations", methods=["GET", "POST"])
def api_investigations():
    if request.method == "GET":
        return jsonify(list_investigations())
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(create_investigation(data.get("name"))), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/investigations/<investigation_id>/activate", methods=["POST"])
def api_activate_investigation(investigation_id):
    try:
        graph = activate_investigation(investigation_id)
        return jsonify({"graph": graph, "investigations": list_investigations()})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/investigations/<investigation_id>", methods=["PATCH", "DELETE"])
def api_investigation_item(investigation_id):
    data = request.get_json(silent=True) or {}
    try:
        if request.method == "PATCH":
            return jsonify(rename_investigation(investigation_id, data.get("name")))
        result = delete_investigation(investigation_id)
        result["deleted_attachments"] = delete_attachments_for_investigation(investigation_id)
        result["investigations"] = list_investigations()
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/investigations/notes", methods=["GET", "POST"])
def api_investigation_notes():
    """List or create notes attached to the active investigation."""
    try:
        if request.method == "GET":
            return jsonify(list_investigation_notes(request.args.get("investigation_id")))
        data = request.get_json(silent=True) or {}
        return jsonify(create_investigation_note(data.get("content"), data.get("investigation_id"))), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/investigations/notes/<note_id>", methods=["DELETE"])
def api_investigation_note_item(note_id):
    try:
        return jsonify(delete_investigation_note(note_id, request.args.get("investigation_id")))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/graph/person-search", methods=["POST"])
def api_graph_person_name_search():
    """Search the global People Database and public profile pages by full name."""
    payload = request.get_json(silent=True) or {}
    name = re.sub(r"\s+", " ", str(payload.get("name") or "")).strip()
    if len(name) < 3 or len(name) > 120 or len(name.split()) < 2:
        return jsonify({"success": False, "error": "Введите ФИО минимум из двух слов (до 120 символов)."}), 400

    normalize_name = lambda value: " ".join(str(value or "").casefold().replace("ё", "е").split())
    try:
        # Search all records and related identifiers, notes, aliases and social profiles.
        local_items = list_people(None, name, limit=None)
    except Exception:
        app.logger.exception("People Database full-name lookup failed")
        return jsonify({"success": False, "error": "Не удалось выполнить поиск в локальной базе людей."}), 500

    allowed_hosts = (
        "vk.com", "ok.ru", "instagram.com", "facebook.com", "linkedin.com",
        "github.com", "t.me", "youtube.com", "youtu.be", "tiktok.com", "x.com", "twitter.com",
    )
    query = '"' + name.replace('"', ' ') + '" (' + " OR ".join("site:" + host for host in allowed_hosts) + ")"
    try:
        response = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={"User-Agent": "Mozilla/5.0 (compatible; OSINT-Panel/1.0)", "Accept": "text/html"},
            timeout=15,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        items, seen = [], set()
        for result in soup.select(".result"):
            anchor = result.select_one("a.result__a")
            if not anchor:
                continue
            href = str(anchor.get("href") or "").strip()
            if "uddg=" in href:
                href = requests.utils.unquote(href.split("uddg=", 1)[1].split("&", 1)[0])
            parsed = urlparse(href)
            host = (parsed.hostname or "").lower().removeprefix("www.")
            if parsed.scheme not in {"http", "https"} or not any(host == allowed or host.endswith("." + allowed) for allowed in allowed_hosts):
                continue
            canonical = parsed._replace(query="", fragment="").geturl()
            if canonical in seen:
                continue
            seen.add(canonical)
            snippet_node = result.select_one(".result__snippet")
            items.append({
                "title": str(anchor.get_text(" ", strip=True))[:180] or host,
                "url": canonical[:1000],
                "snippet": str(snippet_node.get_text(" ", strip=True) if snippet_node else "")[:280],
                "host": host,
            })
            if len(items) >= 20:
                break
    except requests.RequestException as exc:
        app.logger.exception("Public profile name search failed")
        items = []
        external_error = "Внешний поиск временно недоступен; показаны результаты локальной базы."
    else:
        external_error = ""

    # Store new public findings in the global People Database. Results remain
    # explicitly unverified; a search result is not proof of identity.
    saved_person_id = None
    if items:
        try:
            # Keep unverified web candidates separate from any existing person
            # record, even when the full name is identical.
            search_marker = "[Автопоиск ФИО]"
            existing_candidate = next((person for person in list_people(None, name, limit=None)
                                       if normalize_name(person.get("full_name")) == normalize_name(name)
                                       and search_marker in str(person.get("notes") or "")), None)
            if existing_candidate:
                saved_person_id = int(existing_candidate["id"])
            else:
                saved_person_id = create_person({
                    "full_name": name,
                    "notes": search_marker + " Профиль-контейнер для неподтверждённых публичных результатов. Не объединять с другими профилями без проверки личности.",
                }, None)
            with get_db() as conn:
                for item in items:
                    existing = conn.execute(
                        "SELECT id FROM person_social_profiles WHERE person_id=? AND url=? LIMIT 1",
                        (saved_person_id, item["url"]),
                    ).fetchone()
                    if not existing:
                        conn.execute(
                            """INSERT INTO person_social_profiles
                               (person_id, platform, title, url, extra, raw, created_at)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (saved_person_id, item["host"], item["title"], item["url"],
                             item["snippet"], json.dumps(item, ensure_ascii=False),
                             datetime.now(timezone.utc).isoformat(timespec="seconds")),
                        )
                    source_exists = conn.execute(
                        "SELECT id FROM person_sources WHERE person_id=? AND source_url=? LIMIT 1",
                        (saved_person_id, item["url"]),
                    ).fetchone()
                    if not source_exists:
                        conn.execute(
                            """INSERT INTO person_sources
                               (person_id, investigation_id, source_type, source_url, source_note, confidence, observed_at)
                               VALUES (?, NULL, 'web_search', ?, ?, 'unverified', ?)""",
                            (saved_person_id, item["url"],
                             "Найдено DuckDuckGo по запросу ФИО «" + name + "». Совпадение личности не подтверждено.",
                             datetime.now(timezone.utc).isoformat(timespec="seconds")),
                        )
            for item in items:
                item["person_id"] = saved_person_id
        except Exception:
            app.logger.exception("Could not persist public name-search findings to People Database")
            return jsonify({"success": False, "error": "Результаты найдены, но не удалось сохранить их в базу людей."}), 500

    # Keep People Database search results visible in the relationship graph too.
    # Public profile links are explicitly marked as unverified evidence.
    graph_sync = {"success": False, "nodes": 0, "edges": 0}
    try:
        graph_nodes = []
        graph_edges = []
        graph_people = {}
        for person in local_items:
            person_id = int(person.get("id") or 0)
            if person_id <= 0:
                continue
            graph_people[person_id] = person
        if saved_person_id:
            saved_person = get_person(saved_person_id, None) or {
                "id": saved_person_id, "full_name": name
            }
            graph_people[int(saved_person_id)] = saved_person

        for person_id, person in graph_people.items():
            graph_nodes.append({
                "id": f"person:db:{person_id}",
                "type": "person",
                "identity_key": f"person-db:{person_id}",
                "label": str(person.get("full_name") or f"Профиль #{person_id}")[:180],
                "details": f"Локальная база людей · профиль #{person_id}",
                "provenance": {
                    "source": "People Database",
                    "tool_id": "people-name-search",
                    "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "evidence": "Профиль найден в локальной базе. Связи с публичными страницами требуют проверки.",
                },
            })

        if saved_person_id:
            for item in items:
                url = str(item.get("url") or "").strip()
                if not url:
                    continue
                account_id = "account:web:" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
                graph_nodes.append({
                    "id": account_id,
                    "type": "account",
                    "identity_key": "public-url:" + url.casefold(),
                    "label": str(item.get("title") or item.get("host") or "Публичный профиль")[:180],
                    "details": (str(item.get("snippet") or "") + "\n" + url)[:1200],
                    "provenance": {
                        "source": "DuckDuckGo · поиск по ФИО",
                        "tool_id": "people-name-search",
                        "source_url": url,
                        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "evidence": "Поисковый результат по текстовому запросу ФИО; принадлежность аккаунта человеку не подтверждена.",
                    },
                })
                graph_edges.append({
                    "source": f"person:db:{int(saved_person_id)}",
                    "target": account_id,
                    "label": "кандидат публичного профиля · не подтверждено",
                    "directed": True,
                    "provenance": {
                        "source": "DuckDuckGo · поиск по ФИО",
                        "tool_id": "people-name-search",
                        "source_url": url,
                        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "evidence": "Связь создана по совпадению поискового запроса, не является подтверждением личности.",
                    },
                })

        if graph_nodes:
            merged_graph = _merge_into_available_graph({"nodes": graph_nodes, "edges": graph_edges})
            graph_sync = {
                "success": True,
                "nodes": len(graph_nodes),
                "edges": len(graph_edges),
                "investigation_id": merged_graph.get("investigation_id"),
            }
    except Exception:
        app.logger.exception("Could not sync People Database search results to relationship graph")
        graph_sync = {"success": False, "error": "Не удалось обновить граф; записи People Database сохранены."}

    return jsonify({
        "success": True, "query": name,
        "local_items": local_items, "local_count": len(local_items),
        "items": items, "count": len(items), "saved_person_id": saved_person_id,
        "saved_count": len(items),
        "notice": "Новые ссылки сохранены в People Database как неподтверждённые. Проверьте их перед использованием.",
        "external_error": external_error,
        "graph_sync": graph_sync,
        "source": "People Database + DuckDuckGo HTML",
    })


def _merge_into_available_graph(payload):
    """Persist graph data even when the user has not created an investigation."""
    if not list_investigations().get("active_id"):
        create_investigation("Общий граф")
    return merge_graph_data(payload)


@app.route("/api/graph", methods=["GET", "PUT", "DELETE"])
def api_relationship_graph():
    """Чтение, замена или очистка постоянного графа расследований."""
    if request.method == "GET":
        return jsonify(get_graph_data())
    if request.method == "DELETE":
        return jsonify(clear_graph_data())
    data = request.get_json(silent=True) or {}
    try:
        if not list_investigations().get("active_id"):
            create_investigation("Общий граф")
        return jsonify(replace_graph_data(data))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/graph/changes", methods=["GET"])
def api_relationship_graph_changes():
    """Compare the two latest distinct graph states in the active investigation."""
    return jsonify(get_graph_changes(request.args.get("investigation_id")))


@app.route("/api/graph/timeline", methods=["GET"])
def api_relationship_graph_timeline():
    """Return entity and relationship history for the selected investigation."""
    try:
        return jsonify(get_graph_timeline(
            request.args.get("investigation_id"),
            request.args.get("limit", 200),
        ))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/graph/replay", methods=["GET"])
def api_relationship_graph_replay():
    """List saved graph snapshots or fetch one snapshot for read-only replay."""
    try:
        return jsonify(get_graph_replay(
            request.args.get("investigation_id"),
            request.args.get("snapshot_id"),
        ))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@app.route("/api/graph/merge", methods=["POST"], strict_slashes=False)
@app.route("/api/graph/marge", methods=["POST"], strict_slashes=False)
def api_relationship_graph_merge():
    """Добавить сущности и связи в общий граф, не удаляя предыдущие расследования."""
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(_merge_into_available_graph(data))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400



def _save_module_findings(module_id, findings):
    """Persist normalized, source-attributed results in the active investigation."""
    if not isinstance(findings, list) or not findings:
        return 0
    active_id = list_investigations().get("active_id")
    if not active_id:
        return 0
    saved = 0
    for item in findings[:100]:
        if not isinstance(item, dict) or not item.get("value"):
            continue
        try:
            finding = save_finding({
                "module_id": module_id,
                "category": item.get("category") or "public_match",
                "title": item.get("title") or str(item["value"])[:200],
                "value": str(item["value"])[:2000],
                "summary": str(item.get("summary") or "")[:4000],
                "entity_type": item.get("entity_type") or "",
                "entity_label": item.get("entity_label") or str(item["value"])[:180],
                "source_name": item.get("source_name") or module_id,
                "source_url": item.get("source_url") or "",
                "observed_at": item.get("observed_at") or datetime.now(timezone.utc).isoformat(),
                "confidence": item.get("confidence"),
                "metadata": item.get("metadata") or {},
            }, active_id)
            if finding.get("entity_type"):
                try:
                    merge_graph_data({
                        "nodes": [{
                            "id": f"{finding['entity_type']}:{uuid.uuid4().hex[:24]}",
                            "type": finding["entity_type"],
                            "label": finding.get("entity_label") or finding["value"],
                            "details": finding.get("summary") or finding["title"],
                            "provenance": {
                                "source": finding.get("source_name") or module_id,
                                "tool_id": finding["module_id"],
                                "source_url": finding.get("source_url"),
                                "observed_at": finding.get("observed_at"),
                                "confidence": finding.get("confidence"),
                                "evidence": finding.get("summary") or finding["title"],
                            },
                        }],
                        "edges": [],
                    }, active_id)
                except Exception:
                    app.logger.exception("Could not merge %s finding into relationship graph", module_id)
            saved += 1
        except (TypeError, ValueError) as exc:
            app.logger.warning("Could not save %s intelligence finding: %s", module_id, exc)
    return saved


def _findings_from_phone_report(report):
    findings = []
    metadata = report.get("metadata") if isinstance(report.get("metadata"), dict) else {}
    phone = metadata.get("e164")
    if phone:
        findings.append({
            "category": "numbering_metadata", "title": "Метаданные телефонного номера",
            "value": phone, "entity_type": "phone", "entity_label": phone,
            "summary": "Страна: {0}; тип: {1}; оператор исходного диапазона: {2}. Эти сведения не устанавливают владельца и текущее местоположение.".format(
                metadata.get("country_name") or "неизвестно",
                metadata.get("number_type") or "неизвестно",
                metadata.get("carrier") or "неизвестен",
            ),
            "source_name": "libphonenumber", "confidence": 0.95,
            "metadata": {"region": metadata.get("region"), "number_type": metadata.get("number_type"),
                         "carrier": metadata.get("carrier"), "country_name": metadata.get("country_name")},
        })
    public = report.get("public_search") if isinstance(report.get("public_search"), dict) else {}
    for entry in public.get("results") or []:
        findings.append({
            "category": "public_web_mention", "title": entry.get("title") or "Публичное упоминание номера",
            "value": phone or entry.get("url"), "entity_type": "phone",
            "summary": entry.get("snippet") or "Совпадение в публичном поисковом индексе; владелец номера не подтверждён.",
            "source_name": entry.get("source") or public.get("provider_label") or "Публичный веб-поиск",
            "source_url": entry.get("url") or "", "observed_at": entry.get("retrieved_at"),
            "confidence": 0.2, "metadata": {"domain": entry.get("domain"), "confidence_reason": entry.get("confidence_reason")},
        })
    return findings


def _findings_from_email_report(report, email):
    findings = []
    results = report.get("results") if isinstance(report.get("results"), dict) else {}
    # Store only per-source status summaries; never persist raw breach output or account lists.
    statuses = {name: {"status": item.get("status"), "success": bool(item.get("success"))}
                for name, item in results.items() if isinstance(item, dict)}
    if statuses:
        findings.append({
            "category": "authorized_email_check", "title": "Результат проверки разрешённого email",
            "value": email, "entity_type": "email", "entity_label": email,
            "summary": "Статусы источников: " + ", ".join(f"{name}: {item['status']}" for name, item in statuses.items()),
            "source_name": "Email Intelligence", "confidence": 0.5,
            "metadata": {"source_statuses": statuses, "summary": report.get("summary") or {}},
        })
    return findings


@app.route("/api/public-person-search", methods=["POST"])
def api_public_person_search():
    """Search public indexed pages and save source-attributed leads to the active case."""
    data = request.get_json(silent=True) or {}
    tool = get_tool("phone-lookup")
    if tool is None or not hasattr(tool, "search_person"):
        return jsonify({"error": "Инструмент поиска человека недоступен."}), 503
    investigation_id = list_investigations().get("active_id")
    result = tool.search_person(data.get("name", ""), data.get("location", ""))
    saved_count = 0
    person_search = result.get("person_search") if isinstance(result, dict) else None
    people_db_saved = 0
    if result.get("success") and isinstance(person_search, dict):
        name = " ".join(str(data.get("name") or "").split())[:180]
        # Keep public search candidates separate from established people:
        # a matching name alone is not enough to attach evidence to a real profile.
        normalize_name = lambda value: re.sub(r"[^0-9a-zа-я]+", " ", str(value or "").casefold().replace("ё", "е")).strip()
        public_entries = []
        seen_urls = set()
        for entry in (person_search.get("results") or [])[:100]:
            url = str(entry.get("url") or "").strip()
            parsed_url = urlparse(url)
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc or url in seen_urls:
                continue
            seen_urls.add(url)
            public_entries.append(entry)
        if public_entries and name:
            try:
                marker = "[Автопоиск ФИО]"
                candidate = next((person for person in list_people(None, name, limit=500)
                                  if normalize_name(person.get("full_name")) == normalize_name(name)
                                  and marker in str(person.get("notes") or "")), None)
                if candidate:
                    candidate_id = int(candidate["id"])
                else:
                    candidate_id = create_person({
                        "full_name": name,
                        "notes": marker + " Профиль-контейнер для публичных результатов People Search. Совпадение имени не подтверждает личность.",
                    }, None)
                person_search["people_database_person_id"] = candidate_id
                with get_db() as conn:
                    for entry in public_entries:
                        url = str(entry.get("url") or "").strip()
                        title = str(entry.get("title") or entry.get("source") or "Публичная страница")[:180]
                        snippet = str(entry.get("snippet") or "")[:1000]
                        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
                        existing = conn.execute(
                            "SELECT id FROM person_social_profiles WHERE person_id=? AND url=? LIMIT 1",
                            (candidate_id, url),
                        ).fetchone()
                        if not existing:
                            conn.execute(
                                """INSERT INTO person_social_profiles
                                   (person_id, platform, title, url, extra, raw, created_at)
                                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                                (candidate_id, str(entry.get("source") or host or "web")[:80],
                                 title, url, snippet, json.dumps(entry, ensure_ascii=False),
                                 datetime.now(timezone.utc).isoformat(timespec="seconds")),
                            )
                            people_db_saved += 1
                        source_exists = conn.execute(
                            "SELECT id FROM person_sources WHERE person_id=? AND source_url=? LIMIT 1",
                            (candidate_id, url),
                        ).fetchone()
                        if not source_exists:
                            conn.execute(
                                """INSERT INTO person_sources
                                   (person_id, investigation_id, source_type, source_url, source_note, confidence, observed_at)
                                   VALUES (?, NULL, 'public_person_search', ?, ?, 'unverified', ?)""",
                                (candidate_id, url,
                                 "People Search: публичное совпадение по ФИО «" + name + "». Личность не подтверждена. " + snippet[:500],
                                 datetime.now(timezone.utc).isoformat(timespec="seconds")),
                            )
            except Exception:
                app.logger.exception("Could not persist public People Search candidates to People Database")
                result["people_database_save_error"] = "Не удалось сохранить публичные результаты в People Database."
        result["saved_to_people_database"] = people_db_saved
        person_search["saved_to_people_database"] = people_db_saved
        for entry in (person_search.get("results") or [])[:100]:
            url = str(entry.get("url") or "")
            if not url.startswith(("https://", "http://")):
                continue
            saved_count += _save_module_findings("person-intelligence", [{
                "category": "public_name_mention", "title": entry.get("title") or "Публичное упоминание имени",
                "value": name, "entity_type": "person", "entity_label": name,
                "summary": entry.get("snippet") or "Публичное совпадение по имени; личность не подтверждена.",
                "source_name": entry.get("source") or "Публичный веб-поиск", "source_url": url,
                "observed_at": entry.get("retrieved_at"), "confidence": 0.2,
                "metadata": {"domain": entry.get("domain"), "confidence_reason": entry.get("confidence_reason"),
                             "location_query": str(data.get("location") or "")[:100]},
            }])
    if isinstance(result, dict):
        result["saved_to_intelligence"] = saved_count
    try:
        record_tool_run(
            "public-person-search",
            {"name": data.get("name", ""), "location": data.get("location", "")},
            result if result.get("success") else None,
            result.get("error"),
            investigation_id=investigation_id,
        )
    except Exception:
        app.logger.exception("Could not persist public person search")
    return jsonify(result), 200 if result.get("success") else 400


@app.route("/api/tools/<tool_id>/run", methods=["POST"])
def api_tool_run(tool_id):
    """Run a tool and automatically persist normalized phone/email findings."""
    data = request.get_json(silent=True) or {}
    # Bind the execution to the investigation that was active when it started.
    investigation_id = list_investigations().get("active_id")
    result = _run_tool(tool_id, data)
    # Phone checks must survive page reloads and be available on every device
    # using this panel database. Keep both successful and failed attempts.
    if tool_id == "phone-lookup":
        try:
            record_tool_run(
                tool_id,
                {"phone": str(data.get("phone") or "")[:40]},
                result if isinstance(result, dict) else None,
                result.get("error") if isinstance(result, dict) else "Некорректный ответ инструмента",
                investigation_id=investigation_id,
            )
        except Exception:
            app.logger.exception("Could not persist phone lookup history")
    if not result.get("started"):
        # Keep structured AnonSMS failures (error_code/user_message) in history.
        # This is needed to distinguish a rejected SMS from an unknown timeout result.
        history_result = result if result.get("success") or tool_id == "anonsms" else None
        history_params = data
        if tool_id == "google-osint" and result.get("success"):
            source_results = result.get("results") if isinstance(result.get("results"), dict) else {}
            history_result = {
                "success": True,
                "email": str(data.get("email") or ""),
                "summary": result.get("summary") or {},
                "results": {
                    name: {
                        "success": bool(item.get("success")),
                        "status": item.get("status"),
                        "stats": item.get("stats") or {},
                    }
                    for name, item in source_results.items() if isinstance(item, dict)
                },
                "privacy_note": "В истории сохранены только статусы источников; подробный вывод проверок не копируется.",
            }
            history_params = {"email": str(data.get("email") or ""), "authorized": True}
        record_tool_run(
            tool_id,
            history_params,
            history_result,
            result.get("error"),
            investigation_id=investigation_id,
        )
    saved_count = 0
    if result.get("success") and tool_id == "phone-lookup":
        saved_count = _save_module_findings(tool_id, _findings_from_phone_report(result))
    elif result.get("success") and tool_id == "google-osint" and data.get("authorized") is True:
        saved_count = _save_module_findings("email-intelligence", _findings_from_email_report(result, str(data.get("email") or "").strip()))
    if isinstance(result, dict) and saved_count:
        result["saved_to_intelligence"] = saved_count
    # The demo server binds to loopback only; never rewrite this to a LAN/public host.
    if not result.get("success") and result.get("error") == f"Unknown tool: {tool_id}":
        return jsonify({"error": result["error"]}), 404
    return jsonify(result)


def _is_public_host(host: str) -> bool:
    """SSRF защита: запрещаем локальные/приватные адреса и localhost."""
    if not host:
        return False
    h = host.strip().lower()
    if h in {"localhost", "localhost.localdomain"}:
        return False
    try:
        ip = ipaddress.ip_address(h)
        return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved)
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(h, None)
    except OSError:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
                return False
        except ValueError:
            continue
    return True


def _verify_one(url: str, timeout_sec: float = 6.0) -> dict:
    """Check a public URL without following redirects into private network ranges."""
    u = (url or "").strip()
    try:
        parsed = urlparse(u)
        if parsed.scheme not in {"http", "https"}:
            return {"url": u, "ok": False, "error": "bad_scheme"}
        if not _is_public_host(parsed.hostname or ""):
            return {"url": u, "ok": False, "error": "blocked_host"}

        t0 = datetime.now().timestamp()
        current_url = u
        visited = set()
        response = None
        # Never let requests follow redirects automatically: every hop must
        # pass the same public-host check to prevent redirect-based SSRF.
        for _ in range(6):
            if current_url in visited:
                return {"url": u, "ok": False, "error": "redirect_loop"}
            visited.add(current_url)
            response = requests.get(
                current_url,
                timeout=timeout_sec,
                allow_redirects=False,
                headers={"User-Agent": "OSINT-Panel/1.0"},
            )
            if response.status_code not in {301, 302, 303, 307, 308}:
                break
            location = response.headers.get("Location")
            response.close()
            if not location:
                return {"url": u, "ok": False, "error": "redirect_without_location"}
            next_url = urljoin(current_url, location)
            next_parsed = urlparse(next_url)
            if next_parsed.scheme not in {"http", "https"} or not _is_public_host(next_parsed.hostname or ""):
                return {"url": u, "ok": False, "error": "blocked_redirect"}
            current_url = next_url
        else:
            return {"url": u, "ok": False, "error": "too_many_redirects"}

        ms = int((datetime.now().timestamp() - t0) * 1000)
        code = int(getattr(response, "status_code", 0) or 0)
        final = current_url
        # HTTP 200 only proves that a page responded. Many platforms return
        # soft-404 pages or generic landing pages for nonexistent usernames.
        body = str(getattr(response, "text", "") or "")[:12000].lower()
        response.close()
        soft_404_markers = (
            "page not found", "user not found", "profile not found",
            "account not found", "this page does not exist",
            "the page you are looking for", "couldn't find this user",
            "could not find this user", "такой страницы нет",
            "пользователь не найден", "страница не найдена",
        )
        soft_404 = code == 200 and any(marker in body for marker in soft_404_markers)
        try:
            original = urlparse(u)
            resolved = urlparse(final)
            redirected_to_root = bool(
                original.path.strip("/") and not resolved.path.strip("/")
                and (original.hostname or "").lower() == (resolved.hostname or "").lower()
            )
        except Exception:
            redirected_to_root = False
        if code == 404 or soft_404:
            verdict = "not_found"
        elif code in {401, 403, 429}:
            verdict = "blocked"
        elif 200 <= code < 400:
            verdict = "reachable_unconfirmed"
        else:
            verdict = "http_error"
        return {
            "url": u, "ok": verdict == "reachable_unconfirmed", "status": code,
            "final_url": final, "latency_ms": ms, "hint": verdict,
            "soft_404": soft_404, "redirected_to_root": redirected_to_root,
        }
    except requests.Timeout:
        return {"url": u, "ok": False, "error": "timeout"}
    except requests.RequestException as e:
        return {"url": u, "ok": False, "error": "request_error", "detail": str(e)[:200]}
    except Exception as e:
        return {"url": u, "ok": False, "error": "error", "detail": str(e)[:200]}


@app.route("/api/verify/links", methods=["POST"])
def api_verify_links():
    """Проверка URL (серверная, с SSRF-защитой). Body: { urls: string[], timeout_sec?, max_workers? }"""
    data = request.get_json(silent=True) or {}
    urls = data.get("urls") or []
    if not isinstance(urls, list):
        return jsonify({"error": "urls must be list"}), 400
    urls = [str(u).strip() for u in urls if str(u).strip()]
    urls = urls[:150]
    timeout_sec = float(data.get("timeout_sec") or 6.0)
    timeout_sec = max(2.0, min(12.0, timeout_sec))
    max_workers = int(data.get("max_workers") or 18)
    max_workers = max(4, min(32, max_workers))
    out = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(_verify_one, u, timeout_sec) for u in urls]
        for f in as_completed(futs):
            out.append(f.result())
    response_data = {"success": True, "count": len(out), "results": out}
    try:
        record_tool_run(
            "link-verification",
            {"urls": urls, "timeout_sec": timeout_sec, "max_workers": max_workers},
            response_data,
            investigation_id=list_investigations().get("active_id"),
        )
    except Exception:
        app.logger.exception("Could not persist link verification")
    return jsonify(response_data)


@app.route("/api/history", methods=["GET"])
def api_history():
    """История запусков. Query: ?tool_id=anonsms (опционально), ?limit=50."""
    tool_id = request.args.get("tool_id")
    try:
        limit = max(1, min(int(request.args.get("limit", 50) or 50), 200))
        offset = max(0, int(request.args.get("offset", 0) or 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Параметры limit и offset должны быть целыми числами."}), 400
    return jsonify(get_run_history(tool_id=tool_id, limit=limit, offset=offset))


@app.route("/api/history/<int:run_id>", methods=["DELETE"])
def api_history_delete(run_id: int):
    """Удалить один элемент истории."""
    ok = delete_run(run_id)
    return jsonify({"success": ok})


@app.route("/api/history/clear", methods=["POST"])
def api_history_clear():
    """Очистить историю. Body: { tool_id?: "..." }."""
    data = request.get_json(silent=True) or {}
    tool_id = (data.get("tool_id") or "").strip() or None
    deleted = clear_runs(tool_id=tool_id)
    return jsonify({"success": True, "deleted": deleted})


@app.route("/api/tools/anonsms/status", methods=["GET"])
def api_anonsms_status():
    """Return local cooldown and configured key mode; provider/country acceptance is checked on send."""
    configured_key = bool((os.environ.get("TEXTBELT_API_KEY") or "").strip())
    mode = "paid" if configured_key else "free"

    # A read timeout may happen after Textbelt accepted the SMS. Hold a new send
    # for 24 hours to reduce the risk of sending a duplicate message.
    recent = get_run_history(tool_id="anonsms", limit=1)
    if recent:
        recent_result = recent[0].get("result") or {}
        if recent_result.get("error_code") == "delivery_result_unknown":
            try:
                attempted = datetime.strptime(recent[0]["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            except (ValueError, TypeError, KeyError):
                attempted = datetime.now(timezone.utc)
            hold_until = attempted + timedelta(hours=24)
            if datetime.now(timezone.utc) < hold_until:
                return jsonify({
                    "canSend": False, "nextSmsAt": hold_until.isoformat(),
                    "mode": mode, "blockReason": "unknown_result",
                    "message": "Предыдущий запрос завершился тайм-аутом. SMS могла быть принята Textbelt; повторная отправка временно заблокирована, чтобы не создать дубль.",
                })

    if configured_key:
        return jsonify({
            "canSend": True, "nextSmsAt": None, "mode": mode,
            "quotaKnown": False, "keyConfigured": True,
            "message": "Собственный ключ настроен. Остаток платной квоты проверяется ответом Textbelt при отправке.",
        })
    last = get_last_successful_run("anonsms")
    if not last:
        return jsonify({
            "canSend": True, "nextSmsAt": None, "mode": mode,
            "quotaKnown": False, "keyConfigured": False,
            "message": "Локальный 24-часовой интервал не обнаружен. Textbelt всё равно может ограничить бесплатную отправку для выбранной страны.",
        })
    try:
        created = datetime.strptime(last["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        created = datetime.now(timezone.utc)
    next_at = created + timedelta(hours=24)
    now = datetime.now(timezone.utc)
    if now >= next_at:
        return jsonify({
            "canSend": True, "nextSmsAt": None, "mode": mode,
            "quotaKnown": False, "keyConfigured": False,
            "message": "Локальный 24-часовой интервал завершён. Доступность направления определяет Textbelt.",
        })
    return jsonify({
        "canSend": False, "nextSmsAt": next_at.isoformat(), "mode": mode,
        "quotaKnown": False, "keyConfigured": False,
        "message": "Локальный интервал бесплатного режима ещё не завершён.",
    })


@app.route("/api/tools/instagram-bruter/run-status", methods=["GET"])
def api_instagram_bruter_run_status():
    """Живой вывод и статус текущего перебора (для опроса с фронта)."""
    tool = get_tool("instagram-bruter")
    if not tool or not hasattr(tool, "get_run_status"):
        return jsonify({"output": "", "done": True, "result": None, "error": "Инструмент не найден"})
    return jsonify(tool.get_run_status())


@app.route("/api/tools/instagram-bruter/stop", methods=["POST"])
def api_instagram_bruter_stop():
    """Остановить текущий перебор."""
    tool = get_tool("instagram-bruter")
    if not tool or not hasattr(tool, "stop_run"):
        return jsonify({"success": False, "error": "Инструмент не найден"})
    ok, msg = tool.stop_run()
    return jsonify({"success": ok, "message": msg})


@app.route("/api/tools/instagram-bruter/tried-count", methods=["GET"])
def api_instagram_bruter_tried_count():
    """Количество уже проверенных паролей для аккаунта (?username=xxx)."""
    from db import get_instagram_tried_count
    username = (request.args.get("username") or "").strip()
    return jsonify({"count": get_instagram_tried_count(username)})


@app.route("/api/tools/instagram-bruter/clear-tried", methods=["POST"])
def api_instagram_bruter_clear_tried():
    """Сбросить учёт проверенных паролей для аккаунта (чтобы можно было повторить те же пароли)."""
    from db import clear_instagram_tried_passwords
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    if not username:
        return jsonify({"success": False, "error": "Укажите имя аккаунта."})
    clear_instagram_tried_passwords(username)
    return jsonify({"success": True, "message": "Проверенные пароли для этого аккаунта сброшены."})


@app.route("/api/tools/instagram-bruter/found-list", methods=["GET"])
def api_instagram_bruter_found_list():
    """Список найденных учёток (логин/пароль) для отображения в панели."""
    from db import get_instagram_found_list
    limit = min(int(request.args.get("limit", 50) or 50), 200)
    return jsonify({"found": get_instagram_found_list(limit=limit)})


@app.route("/api/tools/instagram-bruter/refresh-lists", methods=["POST"])
def api_instagram_bruter_refresh_lists():
    """Скачать и сохранить списки паролей и прокси для офлайн-работы."""
    tool = get_tool("instagram-bruter")
    if not tool:
        return jsonify({"success": False, "error": "Инструмент не найден"})
    ok_w, msg_w = tool.download_wordlist()
    ok_p, msg_p = tool.refresh_proxy_list()
    return jsonify({
        "success": ok_w and ok_p,
        "wordlist": {"ok": ok_w, "message": msg_w},
        "proxies": {"ok": ok_p, "message": msg_p},
    })


# --- Form Grabber ---
@app.route("/api/tools/formgrab/url", methods=["GET"])
def api_formgrab_url():
    """Создать новую ссылку для захвата форм. Возвращает token и url."""
    token = get_or_create_token()
    url = request.host_url.rstrip("/") + "/grab/" + token
    return jsonify({"token": token, "url": url})


@app.route("/api/tools/formgrab/capture", methods=["POST"])
def api_formgrab_capture():
    """Принять введённые данные с страницы-ловушки."""
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    field = (data.get("field") or "").strip()
    value = (data.get("value") or "").strip()
    ip = request.remote_addr or ""
    if not token:
        return jsonify({"success": False, "error": "token required"}), 400
    add_capture(token, field, value, ip)
    return jsonify({"success": True})


@app.route("/api/tools/formgrab/captures", methods=["GET"])
def api_formgrab_captures():
    """Список захваченных вводов для токена."""
    token = (request.args.get("token") or "").strip()
    limit = min(int(request.args.get("limit", 100) or 100), 500)
    if not token:
        return jsonify({"captures": []})
    return jsonify({"captures": get_captures(token, limit=limit)})


# --- AI Agent (помощник OSINT/Pentest) ---
@app.route("/api/ai/status", methods=["GET"])
def api_ai_status():
    """Доступен ли ИИ-помощник (настроен ли ключ или Ollama)."""
    try:
        from ai_agent import is_ai_available
        return jsonify({"available": is_ai_available()})
    except ImportError:
        return jsonify({"available": False})


@app.route("/api/ai/chat", methods=["POST"])
def api_ai_chat():
    """Чат с ИИ-агентом. ИИ может сам запускать инструменты (ACTION/PARAMS). Body: { "message", "context", "history" }."""
    try:
        from ai_agent import chat_with_tools
    except ImportError:
        return jsonify({"success": False, "error": "Модуль ИИ не найден"}), 500
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"success": False, "error": "Укажите message."}), 400
    result = chat_with_tools(
        user_message=message,
        context=(data.get("context") or "")[:5000],
        history=data.get("history") or [],
        run_tool_fn=run_tool,
        max_tool_steps=15,
    )
    return jsonify(result)


@app.route("/api/ai/suggest", methods=["POST"])
def api_ai_suggest():
    """Подсказки «что делать дальше» по контексту. Body: { "context": "..." }."""
    try:
        from ai_agent import suggest_next_steps
    except ImportError:
        return jsonify({"success": False, "error": "Модуль ИИ не найден"}), 500
    data = request.get_json(silent=True) or {}
    context = (data.get("context") or "").strip()
    return jsonify(suggest_next_steps(context))


@app.route("/api/ai/automate", methods=["POST"])
def api_ai_automate():
    """
    Автономное выполнение: ИИ по цели сам запускает инструменты по очереди.
    Body: { "goal": "разведай домен example.com", "max_steps": 10 }.
    """
    try:
        from ai_agent import get_next_action, is_ai_available
    except ImportError:
        return jsonify({"success": False, "error": "Модуль ИИ не найден"}), 500
    if not is_ai_available():
        return jsonify({"success": False, "error": "ИИ не настроен. Укажите OLLAMA_URL или AI_OPENAI_API_KEY."}), 400
    data = request.get_json(silent=True) or {}
    goal = (data.get("goal") or "").strip()
    if not goal:
        return jsonify({"success": False, "error": "Укажите goal (цель)."}), 400
    max_steps = max(1, min(15, int(data.get("max_steps") or 10)))
    state = {"goal": goal, "steps": []}
    for _ in range(max_steps):
        action = get_next_action(goal, state)
        if action.get("done"):
            return jsonify({
                "success": True,
                "steps": state["steps"],
                "summary": action.get("summary", ""),
                "finished": True,
            })
        tool_id = (action.get("tool_id") or "").strip()
        params = action.get("params") or {}
        if not tool_id:
            return jsonify({
                "success": True,
                "steps": state["steps"],
                "summary": "Агент не указал инструмент.",
                "finished": True,
            })
        result = run_tool(tool_id, params)
        output_full = (result.get("output") or result.get("error") or "")
        output_preview = (output_full[:2000] + "…") if len(output_full) > 2000 else output_full
        state["steps"].append({
            "tool_id": tool_id,
            "params": params,
            "success": bool(result.get("success")),
            "error": result.get("error"),
            "output_preview": output_preview,
        })
    return jsonify({
        "success": True,
        "steps": state["steps"],
        "summary": f"Достигнут лимит шагов ({max_steps}). Итог по последним результатам — см. шаги.",
        "finished": True,
    })



def _local_update_request():
    """Разрешает управление обновлениями только с localhost и same-origin."""
    try:
        if not ipaddress.ip_address(request.remote_addr or "").is_loopback:
            return False
    except ValueError:
        return False
    origin = request.headers.get("Origin")
    if origin:
        parsed = urlparse(origin)
        if parsed.netloc != request.host:
            return False
    return True


@app.route("/api/tools/admin-check", methods=["POST"])
def api_tools_admin_check():
    """Проверяет возможность интерактивной авторизации Polkit без постоянных root-прав."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403
    if os.name != "posix" or not sys.platform.startswith("linux"):
        return jsonify({"success": False, "error": "Интерактивная проверка Polkit поддерживается в Linux."}), 400
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return jsonify({"success": True, "status": "already-root", "message": "Панель уже запущена с правами root. Для повседневной работы это не рекомендуется."})
    pkexec = shutil.which("pkexec")
    if not pkexec:
        return jsonify({"success": False, "status": "missing-pkexec", "error": "Команда pkexec не найдена. Установи policykit-1 и polkit-kde-agent-1, затем перезапусти панель."}), 503
    try:
        proc = subprocess.run(
            [pkexec, "/usr/bin/true"],
            cwd=_PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            env=os.environ.copy(),
        )
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "status": "timeout", "error": "Окно авторизации не завершилось за 3 минуты. Проверь, появилось ли системное окно Polkit."}), 504
    except Exception as exc:
        app.logger.exception("Polkit authorization check failed")
        return jsonify({"success": False, "status": "error", "error": str(exc)[:500]}), 500
    if proc.returncode == 0:
        return jsonify({"success": True, "status": "authorized", "message": "Системная авторизация прошла успешно. Теперь можно устанавливать недостающие системные зависимости."})
    detail = (proc.stderr or proc.stdout or "").strip().lower()
    if any(term in detail for term in ("cancel", "dismiss", "not authorized", "authentication")):
        message = "Авторизация отменена или не пройдена. Повтори проверку и введи пароль в системном окне."
        status = "denied"
    elif "no authentication agent" in detail or "cannot open display" in detail:
        message = "Не найден графический агент Polkit. Запусти панель из рабочего стола KDE и проверь polkit-kde-agent."
        status = "no-agent"
    else:
        message = "Polkit не смог выполнить проверку. " + ((proc.stderr or proc.stdout or "").strip()[-700:] or "Проверь настройки системной авторизации.")
        status = "error"
    return jsonify({"success": False, "status": status, "error": message}), 403


@app.route("/api/tools/dependencies", methods=["GET", "POST"])
def api_tools_dependencies():
    """Проверка зависимостей и запуск фоновой установки с отслеживанием прогресса."""
    global _DEPENDENCY_JOB
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403
    try:
        if request.method == "POST":
            payload = request.get_json(silent=True) or {}
            admin_password = payload.get("admin_password")
            if admin_password is not None and (not isinstance(admin_password, str) or len(admin_password) > 512):
                return jsonify({"success": False, "error": "Некорректный пароль администратора."}), 400
            with _DEPENDENCY_JOB_LOCK:
                if _DEPENDENCY_JOB and _DEPENDENCY_JOB.get("state") == "running":
                    return jsonify({"success": False, "error": "Установка зависимостей уже выполняется."}), 409
                job_id = uuid.uuid4().hex
                _DEPENDENCY_JOB = {"id": job_id, "state": "running", "progress": 0, "stage": "Подготовка установки"}
            threading.Thread(target=_run_dependency_job, args=(job_id, admin_password), daemon=True).start()
            return jsonify({"success": True, "job_id": job_id, "state": "running"}), 202
        return jsonify({"success": True, "tools": inspect_tools()})
    except Exception as exc:
        app.logger.exception("Tool dependency manager failed")
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/tools/dependencies/jobs/<job_id>", methods=["GET"])
def api_tools_dependencies_job(job_id):
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403
    with _DEPENDENCY_JOB_LOCK:
        job = dict(_DEPENDENCY_JOB) if _DEPENDENCY_JOB and _DEPENDENCY_JOB.get("id") == job_id else None
    if not job:
        return jsonify({"success": False, "error": "Задача установки не найдена или устарела."}), 404
    return jsonify({"success": True, **job})



@app.route("/api/system/public-tunnel", methods=["GET", "POST"])
def api_system_public_tunnel():
    """Проверка и установка cloudflared из локальных настроек панели."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Управление установкой разрешено только из локальной панели."}), 403
    if request.method == "GET":
        return jsonify({"success": True, "tunnel": inspect_public_tunnel()})
    payload = request.get_json(silent=True) or {}
    admin_password = payload.get("admin_password")
    if admin_password is not None and (not isinstance(admin_password, str) or len(admin_password) > 512):
        return jsonify({"success": False, "error": "Некорректный пароль администратора."}), 400
    result = install_public_tunnel(admin_password=admin_password)
    return jsonify({"success": bool(result.get("success")), "tunnel": result}), (200 if result.get("success") else 500)


@app.route("/api/system/tunnel-control", methods=["GET", "POST"])
def api_system_tunnel_control():
    """Включение/выключение Serveo/Pinggy из локальных настроек."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Управление туннелем разрешено только из локальной панели."}), 403
    if request.method == "GET":
        return jsonify({"success": True, "tunnel": public_tunnel_status()})
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action") or "").lower()
    if action == "enable":
        port = int(os.environ.get("OSINT_PANEL_PORT", "5000"))
        state = enable_public_tunnel(port)
    elif action == "disable":
        state = disable_public_tunnel()
    else:
        return jsonify({"success": False, "error": "Действие должно быть enable или disable."}), 400
    return jsonify({"success": True, "tunnel": state})


@app.route("/api/system/health", methods=["GET"])
def api_system_health():
    """Локальная диагностика backend, зависимостей инструментов, модулей и диска."""
    try:
        tool_rows = inspect_tools()
        tool_issues = [
            row for row in tool_rows
            if row.get("status") != "ready"
            or row.get("missing_packages")
            or row.get("missing_binaries")
        ]
        # Сводка по каждому зарегистрированному инструменту. Это безопасная
        # статическая проверка: инструменты не запускаются и внешние сервисы
        # не опрашиваются, поэтому побочных действий и расхода API-квот нет.
        dependency_by_id = {
            row.get("id"): row for row in tool_rows
            if row.get("id") and row.get("id") != "osint-panel-core"
        }
        try:
            configured_key_ids = {
                item.get("id") for item in (get_keys_for_api().get("keys") or [])
                if item.get("id") and item.get("isSet")
            }
        except Exception:
            configured_key_ids = set()
        optional_key_groups = {
            "theharvester": ["TH_VIRUSTOTAL_KEY", "TH_HUNTER_KEY"],
            "ai-agent": ["AI_OPENAI_API_KEY", "OPENROUTER_API_KEY", "OLLAMA_URL"],
            "okru-people-import": ["OKRU_APP_ID", "OKRU_PUBLIC_KEY", "OKRU_SECRET_KEY", "OKRU_ACCESS_TOKEN", "OKRU_REFRESH_TOKEN"],
        }
        registry_tools = get_all_tools()
        tool_diagnostics = []
        for tool in registry_tools:
            tool_id = tool.get("id")
            dependency = dependency_by_id.get(tool_id)
            missing_packages = list((dependency or {}).get("missing_packages") or [])
            missing_binaries = list((dependency or {}).get("missing_binaries") or [])
            key_group = optional_key_groups.get(tool_id, [])
            configured_keys = [key for key in key_group if key in configured_key_ids]
            dependency_status = (
                "missing" if missing_packages or missing_binaries
                else "ready" if dependency else "not_declared"
            )
            tool_diagnostics.append({
                "id": tool_id,
                "name": tool.get("name") or tool_id,
                "registered": True,
                "dependency_status": dependency_status,
                "missing_packages": missing_packages,
                "missing_binaries": missing_binaries,
                "credential_status": (
                    "configured" if configured_keys
                    else "optional_not_configured" if key_group
                    else "not_required_or_not_mapped"
                ),
                "configured_credentials_count": len(configured_keys),
                "credential_options_count": len(key_group),
                "execution_tested": False,
                "operational_status": "blocked_by_dependencies" if dependency_status == "missing" else "not_tested",
            })
        module_issues = get_runtime_module_issues()
        try:
            module_total = len(get_navigation_modules())
        except Exception:
            module_total = 0
        disk = shutil.disk_usage(_PROJECT_ROOT)
        free_percent = (disk.free / disk.total * 100) if disk.total else 0
        storage_status = "ok" if free_percent >= 10 else "warning"
        return jsonify({
            "success": True,
            "status": "healthy" if not tool_issues and not module_issues and storage_status == "ok" else "degraded",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "backend": {
                "status": "ok",
                "python_version": platform.python_version(),
                "platform": platform.platform(),
                "process_id": os.getpid(),
            },
            "tools": {
                "total": len(tool_rows),
                "ready": len(tool_rows) - len(tool_issues),
                "issues": tool_issues,
                "registry_total": len(registry_tools),
                "registry": tool_diagnostics,
                "execution_tests_performed": False,
            },
            "modules": {
                "total": module_total,
                "issues": module_issues,
            },
            "storage": {
                "status": storage_status,
                "free_bytes": disk.free,
                "total_bytes": disk.total,
                "free_percent": round(free_percent, 2),
            },
        })
    except Exception as exc:
        app.logger.exception("System health check failed")
        return jsonify({"success": False, "error": str(exc)}), 500



@app.route("/api/system/sync/push", methods=["POST"])
def api_system_sync_push():
    global _UPDATE_JOB
    if not _local_update_request():
        return jsonify({"error": "Доступ разрешён только с этого компьютера."}), 403
    if request.headers.get("X-Requested-With") != "OSINT-Panel":
        return jsonify({"error": "Недопустимый запрос синхронизации."}), 400
    with _UPDATE_JOB_LOCK:
        if _UPDATE_JOB and _UPDATE_JOB.get("state") == "running":
            return jsonify({"error": "Другая операция Git уже выполняется.", "job_id": _UPDATE_JOB["id"]}), 409
        job_id = uuid.uuid4().hex
        _UPDATE_JOB = {"id": job_id, "state": "running", "progress": 0,
                       "stage": "Подготовка отправки", "started_at": datetime.now(timezone.utc).isoformat()}
    threading.Thread(target=_run_publish_job, args=(job_id,), daemon=True).start()
    return jsonify({"job_id": job_id, "state": "running"}), 202


@app.route("/api/system/update", methods=["GET"])
def api_system_update_check():
    if not _local_update_request():
        return jsonify({"error": "Доступ разрешён только с этого компьютера."}), 403
    try:
        return jsonify(check_update())
    except UpdateError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/system/update", methods=["POST"])
def api_system_update_install():
    global _UPDATE_JOB
    if not _local_update_request():
        return jsonify({"error": "Доступ разрешён только с этого компьютера."}), 403
    if request.headers.get("X-Requested-With") != "OSINT-Panel":
        return jsonify({"error": "Недопустимый запрос обновления."}), 400
    with _UPDATE_JOB_LOCK:
        if _UPDATE_JOB and _UPDATE_JOB.get("state") == "running":
            return jsonify({"error": "Обновление уже выполняется.", "job_id": _UPDATE_JOB["id"]}), 409
        job_id = uuid.uuid4().hex
        _UPDATE_JOB = {"id": job_id, "state": "running", "progress": 0, "stage": "Запуск обновления", "started_at": datetime.now(timezone.utc).isoformat()}
    threading.Thread(target=_run_update_job, args=(job_id,), daemon=True).start()
    return jsonify({"job_id": job_id, "state": "running"}), 202


@app.route("/api/system/update/status", methods=["GET"])
def api_system_update_status():
    if not _local_update_request():
        return jsonify({"error": "Доступ разрешён только с этого компьютера."}), 403
    job_id = request.args.get("job_id", "")
    with _UPDATE_JOB_LOCK:
        if not _UPDATE_JOB or _UPDATE_JOB.get("id") != job_id:
            return jsonify({"error": "Задача обновления не найдена."}), 404
        return jsonify(dict(_UPDATE_JOB))


@app.route("/api/settings/keys", methods=["GET"])
def api_settings_keys_get():
    """Список ключей с подсказками и замаскированными значениями."""
    return jsonify(get_keys_for_api())


@app.route("/api/settings/keys", methods=["POST"])
def api_settings_keys_post():
    """Сохранить ключи в .env. Body: { "TEXTBELT_API_KEY": "xxx", ... }."""
    if not _corporate_same_origin_write_allowed():
        return jsonify({"success": False, "error": "Запрос отклонён: требуется same-origin запрос из интерфейса панели."}), 403
    data = request.get_json(silent=True) or {}
    save_keys_from_api(data)
    load_env_into_os()
    return jsonify({"success": True})


@app.route("/api/okru/oauth/start", methods=["GET"])
def api_okru_oauth_start():
    """Запускает серверный OAuth 2.0 flow OK.ru только из локальной панели."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403

    app_id = (os.environ.get("OKRU_APP_ID") or "").strip()
    redirect_uri = (os.environ.get("OKRU_REDIRECT_URI") or "").strip()
    if not redirect_uri:
        redirect_uri = "http://127.0.0.1:5000/api/okru/callback"

    parsed = urlparse(redirect_uri)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or parsed.port != 5000
        or parsed.path != "/api/okru/callback"
        or parsed.query
        or parsed.fragment
    ):
        return jsonify({
            "success": False,
            "error": "Redirect URI должен быть ровно http://127.0.0.1:5000/api/okru/callback.",
        }), 400
    if not app_id:
        return jsonify({"success": False, "error": "Сначала заполните OKRU_APP_ID."}), 400

    state = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    with _OKRU_OAUTH_STATE_LOCK:
        expired = [
            key for key, item in _OKRU_OAUTH_STATES.items()
            if item["created_at"] < now - timedelta(minutes=10)
        ]
        for key in expired:
            _OKRU_OAUTH_STATES.pop(key, None)
        _OKRU_OAUTH_STATES[state] = {
            "created_at": now,
            "redirect_uri": redirect_uri,
        }

    authorize_url = "https://connect.ok.ru/oauth/authorize?" + urlencode({
        "client_id": app_id,
        "scope": "VALUABLE_ACCESS",
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "state": state,
    })
    return redirect(authorize_url, code=302)


@app.route("/api/okru/callback", methods=["GET"])
def api_okru_oauth_callback():
    """Принимает OAuth code от OK.ru, проверяет state и сохраняет токены локально."""
    if not _local_update_request():
        return Response("Доступ разрешён только с этого компьютера.", status=403, mimetype="text/plain")

    state = (request.args.get("state") or "").strip()
    code = (request.args.get("code") or "").strip()
    oauth_error = (request.args.get("error_description") or request.args.get("error") or "").strip()
    if oauth_error:
        return Response(
            "OK.ru не завершил авторизацию. Вернитесь в панель и повторите подключение.",
            status=400,
            mimetype="text/plain",
        )
    if not state or not code:
        return Response("В ответе OK.ru отсутствует code или state.", status=400, mimetype="text/plain")

    now = datetime.now(timezone.utc)
    with _OKRU_OAUTH_STATE_LOCK:
        state_data = _OKRU_OAUTH_STATES.pop(state, None)
    if not state_data or state_data["created_at"] < now - timedelta(minutes=10):
        return Response(
            "Запрос авторизации устарел или не прошёл проверку безопасности. Запустите подключение заново.",
            status=400,
            mimetype="text/plain",
        )

    app_id = (os.environ.get("OKRU_APP_ID") or "").strip()
    app_secret = (os.environ.get("OKRU_SECRET_KEY") or "").strip()
    if not app_id or not app_secret:
        return Response("В локальных настройках не заполнены App ID или Secret Key.", status=400, mimetype="text/plain")

    try:
        token_response = requests.post(
            "https://api.ok.ru/oauth/token.do",
            data={
                "code": code,
                "redirect_uri": state_data["redirect_uri"],
                "grant_type": "authorization_code",
                "client_id": app_id,
                "client_secret": app_secret,
            },
            timeout=20,
            headers={"User-Agent": "OSINT-Panel/OK.ru-OAuth"},
        )
        token_response.raise_for_status()
        token_payload = token_response.json()
    except requests.Timeout:
        return Response("OK.ru не ответил при обмене кода на токен. Повторите авторизацию.", status=504, mimetype="text/plain")
    except requests.RequestException:
        return Response("Не удалось связаться с OAuth-сервером OK.ru.", status=502, mimetype="text/plain")
    except ValueError:
        return Response("OAuth-сервер OK.ru вернул неизвестный формат ответа.", status=502, mimetype="text/plain")

    access_token = str(token_payload.get("access_token") or "").strip() if isinstance(token_payload, dict) else ""
    refresh_token = str(token_payload.get("refresh_token") or "").strip() if isinstance(token_payload, dict) else ""
    if not access_token:
        return Response("OK.ru не выдал access_token. Проверьте права приложения и повторите авторизацию.", status=502, mimetype="text/plain")

    # Для OAuth-сессии OK.ru REST-подпись использует MD5(access_token + application_secret_key).
    session_secret = hashlib.md5((access_token + app_secret).encode("utf-8")).hexdigest()
    save_keys_from_api({
        "OKRU_ACCESS_TOKEN": access_token,
        "OKRU_SESSION_SECRET_KEY": session_secret,
        "OKRU_REFRESH_TOKEN": refresh_token,
    })
    load_env_into_os()
    return Response(
        "Авторизация OK.ru завершена. Access Token сохранён локально в .env. "
        "Можно закрыть эту вкладку и проверить подключение в OSINT Panel.",
        status=200,
        mimetype="text/plain",
    )


@app.route("/api/okru/user-info", methods=["POST"])
def api_okru_user_info():
    """Получает доступные поля профиля OK.ru по UID через официальный users.getInfo."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403

    data = request.get_json(silent=True) or {}
    uid = str(data.get("uid") or "").strip()
    if not re.fullmatch(r"[0-9]{5,24}", uid):
        return jsonify({"success": False, "error": "Укажите корректный числовой UID профиля OK.ru."}), 400

    required = {
        "OKRU_PUBLIC_KEY": "Public Key",
        "OKRU_ACCESS_TOKEN": "Access Token",
        "OKRU_SESSION_SECRET_KEY": "Session Secret Key",
    }
    missing = [label for key, label in required.items() if not (os.environ.get(key) or "").strip()]
    if missing:
        return jsonify({"success": False, "error": "Не заполнены обязательные настройки: " + ", ".join(missing) + "."}), 400

    params = {
        "application_key": os.environ["OKRU_PUBLIC_KEY"].strip(),
        "format": "json",
        "method": "users.getInfo",
        "uids": uid,
        "fields": "uid,name,first_name,last_name,gender,birthday,age,location,pic_2,url_profile",
        "emptyPictures": "true",
        "access_token": os.environ["OKRU_ACCESS_TOKEN"].strip(),
    }
    signature_source = "".join(
        f"{key}={params[key]}" for key in sorted(params) if key != "access_token"
    ) + os.environ["OKRU_SESSION_SECRET_KEY"].strip()
    params["sig"] = hashlib.md5(signature_source.encode("utf-8")).hexdigest()

    try:
        response = requests.post(
            "https://api.ok.ru/fb.do",
            data=params,
            timeout=15,
            headers={"User-Agent": "OSINT-Panel/OK.ru-user-lookup"},
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout:
        return jsonify({"success": False, "error": "OK.ru не ответил за 15 секунд. Повторите поиск позже."}), 504
    except requests.RequestException:
        return jsonify({"success": False, "error": "Не удалось связаться с API OK.ru."}), 502
    except ValueError:
        return jsonify({"success": False, "error": "OK.ru вернул ответ в неизвестном формате."}), 502

    if isinstance(payload, dict) and payload.get("error_code"):
        code = payload.get("error_code")
        safe_messages = {
            102: "Сессия OK.ru истекла. Повторно подключите аккаунт.",
            104: "Неверная подпись запроса. Проверьте настройки OK.ru.",
            105: "Недостаточно прав приложения для получения информации профиля.",
        }
        return jsonify({
            "success": False,
            "error": safe_messages.get(code, f"OK.ru API вернул ошибку {code}: {str(payload.get('error_msg') or '')[:200]}"),
            "error_code": code,
        }), 502

    profiles = payload if isinstance(payload, list) else ([payload] if isinstance(payload, dict) else [])
    profile = next((item for item in profiles if isinstance(item, dict)), None)
    if not profile:
        return jsonify({"success": False, "error": "Профиль не найден или OK.ru не вернул доступные данные."}), 404

    allowed_fields = ("uid", "name", "first_name", "last_name", "gender", "birthday", "age", "location", "pic_2", "url_profile")
    result = {key: profile.get(key) for key in allowed_fields if profile.get(key) not in (None, "")}
    result["uid"] = str(result.get("uid") or uid)
    return jsonify({
        "success": True,
        "profile": result,
        "source": "Официальный OK.ru API · users.getInfo",
        "privacy_note": "Возвращены только поля, доступные приложению через API с учётом настроек приватности OK.ru.",
    })




def _okru_signed_request(method, values):
    """Выполняет подписанный запрос к официальному OK.ru REST API."""
    access_token = (os.environ.get("OKRU_ACCESS_TOKEN") or "").strip()
    public_key = (os.environ.get("OKRU_PUBLIC_KEY") or "").strip()
    session_secret = (os.environ.get("OKRU_SESSION_SECRET_KEY") or "").strip()
    if not access_token or not public_key or not session_secret:
        raise ValueError("Сначала подключите OK.ru в настройках API.")

    params = {
        "application_key": public_key,
        "format": "json",
        "method": method,
        **values,
        "access_token": access_token,
    }
    signature_source = "".join(
        f"{key}={params[key]}" for key in sorted(params) if key != "access_token"
    ) + session_secret
    params["sig"] = hashlib.md5(signature_source.encode("utf-8")).hexdigest()
    response = requests.post(
        "https://api.ok.ru/fb.do",
        data=params,
        timeout=20,
        headers={"User-Agent": "OSINT-Panel/OK.ru-profile-import"},
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error_code"):
        code = payload.get("error_code")
        detail = str(payload.get("error_msg") or "").strip()
        messages = {
            100: "OK.ru отклонил один из параметров запроса.",
            102: "Сессия OK.ru истекла. Повторно подключите аккаунт.",
            103: "OK.ru отклонил ключ сессии. Повторно подключите аккаунт.",
            104: "OK.ru отклонил подпись запроса. Проверьте настройки API.",
            105: "Недостаточно разрешений приложения OK.ru.",
        }
        message = messages.get(code, f"OK.ru API вернул ошибку {code}.")
        if detail:
            message += " Подробности API: " + detail[:300]
        raise RuntimeError(message)
    return payload


def _okru_profile_from_url(profile_url):
    """Разрешает полную или короткую ссылку OK.ru и получает доступные поля."""
    raw_url = str(profile_url or "").strip()
    if not raw_url:
        raise ValueError("Вставьте ссылку на профиль OK.ru.")
    # Пользователи часто копируют адрес без https://.
    candidate_url = raw_url if re.match(r"^https?://", raw_url, re.IGNORECASE) else "https://" + raw_url
    parsed = urlparse(candidate_url)
    host = (parsed.hostname or "").lower().rstrip(".")
    allowed_hosts = {
        "ok.ru", "www.ok.ru", "m.ok.ru",
        "odnoklassniki.ru", "www.odnoklassniki.ru", "m.odnoklassniki.ru",
    }
    if parsed.scheme not in ("http", "https") or host not in allowed_hosts:
        raise ValueError("Поддерживаются ссылки на ok.ru или odnoklassniki.ru.")
    if parsed.username or parsed.password:
        raise ValueError("Ссылка содержит недопустимые данные авторизации.")
    if parsed.port and parsed.port not in (80, 443):
        raise ValueError("Ссылка OK.ru содержит нестандартный порт.")
    # Убираем мобильный/www-префикс и фрагмент, чтобы API получил канонический URL.
    canonical_host = "odnoklassniki.ru" if "odnoklassniki.ru" in host else "ok.ru"
    normalized_url = parsed._replace(
        scheme="https", netloc=canonical_host, fragment=""
    ).geturl()

    # Для стандартной ссылки ok.ru/profile/<UID> ID уже содержится в URL.
    # Не заставляем API повторно разрешать такую ссылку через url.getInfo.
    path_match = re.search(r"/profile/(\d{5,24})(?:/|$)", parsed.path, re.IGNORECASE)
    uid = path_match.group(1) if path_match else ""
    if not uid:
        resolved = _okru_signed_request("url.getInfo", {"url": normalized_url})
        if not isinstance(resolved, dict):
            raise RuntimeError("OK.ru не смог определить объект по этой ссылке.")
        object_type = str(resolved.get("type") or "").upper()
        if object_type not in ("USER", "PROFILE", "USER_PROFILE"):
            raise ValueError("Эта ссылка ведёт не на личный профиль пользователя OK.ru.")
        uid = str(resolved.get("objectIdStr") or resolved.get("objectId") or "").strip()
    if not re.fullmatch(r"[0-9]{5,24}", uid):
        raise RuntimeError("OK.ru не вернул корректный идентификатор профиля.")

    # Запрашиваем расширенный набор полей, документированных OK.ru.
    # API сам исключает сведения, которые недоступны из-за приватности или прав приложения.
    fields = ",".join((
        "uid", "name", "first_name", "last_name", "gender", "birthday", "age",
        "location", "city_of_birth", "location_of_birth", "locale",
        "pic_2", "pic_3", "pic_4", "pic_5", "pic_full", "pic_max",
        "pic1024x768", "pic640x480", "url_profile", "bio", "current_status",
        "current_status_date", "followers_count", "friends_count",
        "common_friends_count", "online", "last_online", "last_online_ms",
        "modified_ms", "has_daily_photo", "premium",
    ))
    result = _okru_signed_request("users.getInfo", {
        "uids": uid,
        "fields": fields,
        "emptyPictures": "true",
    })
    profiles = result if isinstance(result, list) else ([result] if isinstance(result, dict) else [])
    profile = next((item for item in profiles if isinstance(item, dict)), None)
    if not profile:
        raise RuntimeError("OK.ru не вернул доступные сведения об этом профиле.")

    allowed = (
        "uid", "name", "first_name", "last_name", "gender", "birthday", "age",
        "location", "city_of_birth", "location_of_birth", "locale",
        "pic_2", "pic_3", "pic_4", "pic_5", "pic_full", "pic_max",
        "pic1024x768", "pic640x480", "url_profile", "bio", "current_status",
        "current_status_date", "followers_count", "friends_count",
        "common_friends_count", "online", "last_online", "last_online_ms",
        "modified_ms", "has_daily_photo", "premium",
    )
    clean = {key: profile[key] for key in allowed if profile.get(key) not in (None, "")}
    clean["uid"] = str(clean.get("uid") or uid)
    clean["url_profile"] = str(clean.get("url_profile") or normalized_url)
    return clean


@app.route("/api/people/social/<int:social_id>", methods=["PATCH", "DELETE"])
def api_people_social_item(social_id):
    """Обновляет или удаляет социальный профиль по его ID."""
    with get_db() as conn:
        row = conn.execute(
            """SELECT s.id, s.person_id, s.platform, s.title, s.url, s.extra, s.raw
               FROM person_social_profiles s
               WHERE s.id=?""",
            (social_id,),
        ).fetchone()
        if not row:
            return jsonify({"error": "Социальный профиль не найден."}), 404
        if request.method == "DELETE":
            old_social = dict(row)
            conn.execute("DELETE FROM person_social_profiles WHERE id=?", (social_id,))
            _audit_person_change(conn, old_social["person_id"], "social_deleted", old_social, {})
            return jsonify({"success": True})
        old_social = dict(row)
        payload = request.get_json(silent=True) or {}
        allowed = {"platform": 40, "title": 180, "url": 1500, "extra": 500, "raw": 2000}
        fields, values = [], []
        current = dict(row)
        for key, limit in allowed.items():
            if key in payload:
                value = str(payload.get(key) or "").strip()[:limit]
                fields.append(f"{key}=?")
                values.append(value)
                current[key] = value
        if not current.get("platform") or not (current.get("url") or current.get("title")):
            return jsonify({"error": "Укажите платформу и ссылку или имя профиля."}), 400
        if fields:
            values.append(social_id)
            conn.execute(
                "UPDATE person_social_profiles SET " + ", ".join(fields) + " WHERE id=?",
                values,
            )
            new_social = dict(conn.execute("SELECT * FROM person_social_profiles WHERE id=?", (social_id,)).fetchone())
            if old_social != new_social:
                _audit_person_change(conn, old_social["person_id"], "social_updated", old_social, new_social)
    return jsonify({"success": True})


@app.route("/api/people/<int:person_id>/social/import", methods=["POST"])
def api_people_social_import(person_id):
    """Импортирует доступные сведения OK.ru в существующую карточку человека."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403
    payload = request.get_json(silent=True) or {}
    profile_url = str(payload.get("url") or "").strip()[:1500]
    if not profile_url:
        return jsonify({"success": False, "error": "Вставьте ссылку на профиль OK.ru."}), 400

    try:
        profile = _okru_profile_from_url(profile_url)
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except requests.Timeout:
        return jsonify({"success": False, "error": "OK.ru не ответил вовремя. Повторите импорт позже."}), 504
    except requests.RequestException:
        return jsonify({"success": False, "error": "Не удалось связаться с API OK.ru."}), 502
    except RuntimeError as exc:
        return jsonify({"success": False, "error": str(exc)}), 502
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "OK.ru вернул ответ в неизвестном формате."}), 502

    uid = profile["uid"]
    canonical_url = profile.get("url_profile") or profile_url
    display_name = str(profile.get("name") or "Профиль OK.ru").strip()[:180]
    location = profile.get("location") if isinstance(profile.get("location"), dict) else {}
    city = str(location.get("city") or "").strip()[:120]
    country = str(location.get("countryName") or location.get("country") or "").strip()[:120]
    imported_fields = []
    duplicate_social = False
    duplicate_record = False

    with get_db() as conn:
        person = conn.execute(
            "SELECT id, full_name, birth_date, age, city, country, avatar FROM people WHERE id=?",
            (person_id,),
        ).fetchone()
        if not person:
            return jsonify({"success": False, "error": "Карточка человека не найдена в базе людей."}), 404

        existing_social = conn.execute(
            """SELECT id FROM person_social_profiles
               WHERE person_id=? AND lower(platform) IN ('ok.ru','одноклассники','ok')
               AND (url=? OR raw LIKE ?) LIMIT 1""",
            (person_id, canonical_url, f"%{uid}%"),
        ).fetchone()
        if existing_social:
            duplicate_social = True
            # Важно: обновляем UID и raw-профиль даже у уже существующей записи.
            # Ранее повторный импорт оставлял старую строку без UID, из-за чего
            # импорт фотографий пытался разрешить короткую ссылку через url.getInfo.
            conn.execute(
                """UPDATE person_social_profiles
                   SET title=?, url=?, extra=?, raw=?
                   WHERE id=? AND person_id=?""",
                (
                    display_name, canonical_url,
                    json.dumps({"uid": uid}, ensure_ascii=False),
                    json.dumps(profile, ensure_ascii=False),
                    existing_social["id"], person_id,
                ),
            )
        else:
            conn.execute(
                """INSERT INTO person_social_profiles
                   (person_id, platform, title, url, extra, raw, created_at)
                   VALUES (?, 'Одноклассники', ?, ?, ?, ?, ?)""",
                (
                    person_id, display_name, canonical_url,
                    json.dumps({"uid": uid}, ensure_ascii=False),
                    json.dumps(profile, ensure_ascii=False),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            imported_fields.append("социальный профиль")

        summary_lines = [
            "Источник: Одноклассники (OK.ru)",
            f"UID: {uid}",
            f"Имя: {display_name}",
        ]
        # Сохраняем только поля, которые реально вернул официальный API.
        field_labels = {
            "first_name": "Имя",
            "last_name": "Фамилия",
            "gender": "Пол",
            "birthday": "Дата рождения",
            "age": "Возраст",
            "city_of_birth": "Место рождения",
            "location_of_birth": "Регион рождения",
            "locale": "Язык профиля",
            "bio": "Описание",
            "current_status": "Текущий статус",
            "current_status_date": "Дата статуса",
            "followers_count": "Подписчики",
            "friends_count": "Друзья",
            "common_friends_count": "Общие друзья",
            "online": "Онлайн",
            "last_online": "Последний раз в сети",
            "last_online_ms": "Последняя активность (время API)",
            "modified_ms": "Обновление профиля (время API)",
            "has_daily_photo": "Ежедневное фото",
            "premium": "Premium",
        }
        for field, label in field_labels.items():
            value = profile.get(field)
            if value not in (None, ""):
                if field in ("bio", "current_status"):
                    value = str(value).strip()[:1500]
                summary_lines.append(f"{label}: {value}")
        if city:
            summary_lines.append(f"Город: {city}")
        if country:
            summary_lines.append(f"Страна: {country}")
        summary = "\n".join(summary_lines)
        raw_marker = f"ok.ru:uid:{uid}"
        existing_record = conn.execute(
            """SELECT id FROM person_records
               WHERE person_id=? AND category='social_import' AND raw_text=? LIMIT 1""",
            (person_id, raw_marker),
        ).fetchone()
        if existing_record:
            duplicate_record = True
            # Повторный импорт обновляет сведения из источника, а не создаёт копии.
            conn.execute(
                "UPDATE person_records SET text=?, created_at=? WHERE id=?",
                (summary, datetime.now(timezone.utc).isoformat(timespec="seconds"), existing_record["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO person_records
                   (person_id, text, category, raw_text, created_at)
                   VALUES (?, ?, 'social_import', ?, ?)""",
                (person_id, summary, raw_marker, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            imported_fields.append("сведения профиля")

        updates = {}
        if not str(person["full_name"] or "").strip() and display_name != "Профиль OK.ru":
            updates["full_name"] = display_name
        if not str(person["city"] or "").strip() and city:
            updates["city"] = city
        if not str(person["country"] or "").strip() and country:
            updates["country"] = country
        birthday = str(profile.get("birthday") or "").strip()
        if not str(person["birth_date"] or "").strip() and birthday:
            # OK.ru обычно отдаёт дату как DD.MM.YYYY; поддерживаем также ISO.
            parsed_birthday = None
            for date_format in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
                try:
                    parsed_birthday = datetime.strptime(birthday[:10], date_format).date()
                    break
                except ValueError:
                    continue
            if parsed_birthday and parsed_birthday.year >= 1900:
                updates["birth_date"] = parsed_birthday.isoformat()
        api_age = profile.get("age")
        if not person["age"] and str(api_age or "").isdigit():
            numeric_age = int(api_age)
            if 0 <= numeric_age <= 120:
                updates["age"] = numeric_age
        avatar_url = str(profile.get("pic_2") or profile.get("pic_3") or "").strip()
        if not str(person["avatar"] or "").strip() and avatar_url.startswith("https://"):
            updates["avatar"] = avatar_url
        if updates:
            assignments = ", ".join(f"{key}=?" for key in updates)
            conn.execute(
                f"UPDATE people SET {assignments}, updated_at=? WHERE id=?",
                (*updates.values(), datetime.now(timezone.utc).isoformat(timespec="seconds"), person_id),
            )
            imported_fields.extend(updates.keys())

        source_exists = conn.execute(
            """SELECT id FROM person_sources
               WHERE person_id=? AND source_type='social_profile' AND source_url=? LIMIT 1""",
            (person_id, canonical_url),
        ).fetchone()
        if not source_exists:
            conn.execute(
                """INSERT INTO person_sources
                   (person_id, investigation_id, source_type, source_url, source_note,
                    confidence, observed_at, created_at)
                   VALUES (?, ?, 'social_profile', ?, ?, 'api_verified', ?, ?)""",
                (
                    person_id, None, canonical_url, f"OK.ru UID {uid}",
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )

        history_details = {
            "uid": uid,
            "profile_name": display_name,
            "imported_fields": imported_fields,
            "duplicate_social_profile": duplicate_social,
            "duplicate_profile_record": duplicate_record,
            "photo_import": "separate_action",
            "videos": "not_imported",
        }
        conn.execute(
            """INSERT INTO person_import_history
               (person_id, platform, import_type, status, summary, details_json, created_at)
               VALUES (?, 'Одноклассники', 'profile', ?, ?, ?, ?)""",
            (
                person_id, "success" if imported_fields else "duplicate",
                "Импорт профиля: " + (", ".join(imported_fields) if imported_fields else "данные уже были в карточке"),
                json.dumps(history_details, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )

    return jsonify({
        "success": True,
        "profile": profile,
        "imported": imported_fields,
        "duplicate": duplicate_social and duplicate_record and not imported_fields,
        "duplicates": {"social_profile": duplicate_social, "profile_record": duplicate_record},
        "media": {
            "photos": "available_on_demand",
            "videos": "not_supported_by_rest_api",
            "note": "Фотографии импортируются отдельной кнопкой из доступных альбомов OK.ru; чтение видео профиля стандартным REST API не подтверждено.",
        },
        "message": "Доступные сведения OK.ru добавлены в карточку человека. Существующие данные не перезаписаны.",
    }), 200


def _okru_extract_photo_url(photo):
    """Извлекает URL изображения из известных полей ответа OK.ru, включая вложенные размеры."""
    preferred = (
        "standard_url", "preview_url", "pic_full", "pic_max",
        "pic640x480", "pic1024x768", "pic_5", "pic_4", "pic_3",
        "pic128x128", "pic50x50", "pic_2", "pic_1", "pic_640", "pic_320",
        "url",
    )
    queue = [photo]
    visited = set()
    while queue:
        current = queue.pop(0)
        if isinstance(current, dict):
            identity = id(current)
            if identity in visited:
                continue
            visited.add(identity)
            for key in preferred:
                value = current.get(key)
                if isinstance(value, str) and value.strip().startswith(("https://", "http://")):
                    return value.strip(), key
            for value in current.values():
                if isinstance(value, (dict, list)):
                    queue.append(value)
        elif isinstance(current, list):
            queue.extend(value for value in current if isinstance(value, (dict, list)))
    return "", ""


def _okru_photo_download(photo_url):
    """Скачивает только изображения с официальных CDN-доменов OK.ru."""
    current = str(photo_url or "").strip()
    allowed_suffixes = (".okcdn.ru", ".mycdn.me", ".ok.ru")
    for _ in range(4):
        parsed = urlparse(current)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not any(host == suffix.lstrip(".") or host.endswith(suffix) for suffix in allowed_suffixes):
            raise ValueError("OK.ru вернул ссылку на изображение с неподдерживаемого домена.")
        response = requests.get(
            current, timeout=20, stream=True, allow_redirects=False,
            headers={"User-Agent": "OSINT-Panel/OK.ru-media-import"},
        )
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location:
                raise ValueError("CDN OK.ru вернул некорректное перенаправление.")
            from urllib.parse import urljoin
            current = urljoin(current, location)
            continue
        response.raise_for_status()
        content_type = (response.headers.get("Content-Type") or "").split(";", 1)[0].lower()
        extensions = {
            "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
            "image/gif": ".gif", "image/bmp": ".bmp",
        }
        extension = extensions.get(content_type)
        if not extension:
            response.close()
            raise ValueError("Сервер OK.ru вернул неподдерживаемый формат изображения.")
        chunks, total = [], 0
        try:
            for chunk in response.iter_content(64 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > 15 * 1024 * 1024:
                    raise ValueError("Изображение превышает лимит 15 МБ.")
                chunks.append(chunk)
        finally:
            response.close()
        return b"".join(chunks), extension
    raise ValueError("Слишком много перенаправлений при загрузке изображения.")


@app.route("/api/people/<int:person_id>/social/import-photos", methods=["POST"])
def api_people_social_import_photos(person_id):
    """Импортирует доступные фотоальбомы OK.ru в локальную галерею карточки."""
    if not _local_update_request():
        return jsonify({"success": False, "error": "Доступ разрешён только с этого компьютера."}), 403
    active_id = list_investigations().get("active_id")
    if not active_id:
        return jsonify({"success": False, "error": "Нет активного расследования."}), 400
    with get_db() as conn:
        person = conn.execute(
            "SELECT id FROM people WHERE id=? AND investigation_id=?",
            (person_id, active_id),
        ).fetchone()
        if not person:
            return jsonify({"success": False, "error": "Карточка человека не найдена."}), 404
        profiles = conn.execute(
            """SELECT id, raw, url, extra, title FROM person_social_profiles
               WHERE person_id=? AND (
                   lower(platform) IN ('одноклассники','ok.ru','ok')
                   OR lower(platform) LIKE '%однокласс%'
               )
               ORDER BY id DESC""",
            (person_id,),
        ).fetchall()
    uid = ""
    profile_url = ""
    selected_social_id = None
    resolver_error = ""
    payload = request.get_json(silent=True) or {}
    requested_url = str(payload.get("url") or "").strip()
    if requested_url:
        profile_url = requested_url
    for item in profiles:
        raw_text = str(item["raw"] or "").strip()
        extra_text = str(item["extra"] or "").strip()
        for candidate in (raw_text, extra_text):
            try:
                parsed_data = json.loads(candidate) if candidate else {}
            except (TypeError, ValueError):
                parsed_data = {}
            if isinstance(parsed_data, dict):
                possible_uid = str(parsed_data.get("uid") or "").strip()
                if re.fullmatch(r"[0-9]{5,24}", possible_uid):
                    uid = possible_uid
                    selected_social_id = item["id"]
                    break
            # Старые записи могли содержать UID обычным текстом.
            match = re.search(r"(?:uid|user(?:_id)?|id)\s*[:=#-]?\s*(\d{5,24})", candidate, re.I)
            if match and not uid:
                uid = match.group(1)
                selected_social_id = item["id"]
        if not profile_url:
            profile_url = str(item["url"] or "").strip()
            selected_social_id = selected_social_id or item["id"]
        if not uid:
            for candidate in (str(item["url"] or ""), raw_text, extra_text):
                match = re.search(r"https?://(?:www\.)?(?:ok\.ru|odnoklassniki\.ru)/profile/(\d{5,24})", candidate, re.I)
                if match:
                    uid = match.group(1)
                    selected_social_id = item["id"]
                    break
        if re.fullmatch(r"[0-9]{5,24}", uid):
            break

    # Совместимость со старыми импортами: UID мог сохраниться только
    # в raw_text записи person_records, а не в person_social_profiles.
    if not re.fullmatch(r"[0-9]{5,24}", uid):
        with get_db() as conn:
            imported_records = conn.execute(
                """SELECT raw_text FROM person_records
                   WHERE person_id=? AND category='social_import'
                   ORDER BY id DESC LIMIT 30""",
                (person_id,),
            ).fetchall()
        for record in imported_records:
            marker = str(record["raw_text"] or "")
            match = re.search(r"ok\.ru:uid:(\d{5,24})", marker, re.I)
            if match:
                uid = match.group(1)
                break

    # Если UID ещё не известен, разрешаем короткую ссылку через официальный API.
    if not re.fullmatch(r"[0-9]{5,24}", uid) and profile_url:
        try:
            imported_profile = _okru_profile_from_url(profile_url)
            uid = str(imported_profile.get("uid") or "").strip()
            if re.fullmatch(r"[0-9]{5,24}", uid):
                with get_db() as conn:
                    conn.execute(
                        """UPDATE person_social_profiles
                           SET raw=?, extra=?
                           WHERE id=? AND person_id=?""",
                        (
                            json.dumps(imported_profile, ensure_ascii=False),
                            json.dumps({"uid": uid}, ensure_ascii=False),
                            selected_social_id, person_id,
                        ),
                    )
        except (ValueError, RuntimeError, requests.RequestException) as exc:
            resolver_error = str(exc)

    if not re.fullmatch(r"[0-9]{5,24}", uid):
        message = "Не удалось определить UID профиля OK.ru. Повторно импортируйте профиль по полной ссылке."
        if resolver_error:
            message += " " + resolver_error
        elif not profile_url:
            message += " В карточке не заполнено поле ссылки на профиль."
        else:
            message += " Поддерживается ссылка вида https://ok.ru/profile/123456789."
        return jsonify({"success": False, "error": message}), 400

    # Проверяем UID через users.getInfo до запроса альбомов.
    try:
        verified = _okru_signed_request("users.getInfo", {
            "uids": uid, "fields": "uid,name,url_profile", "emptyPictures": "true",
        })
        verified_items = verified if isinstance(verified, list) else ([verified] if isinstance(verified, dict) else [])
        if not any(isinstance(item, dict) and str(item.get("uid") or "") == uid for item in verified_items):
            return jsonify({"success": False, "error": "OK.ru не подтвердил UID профиля " + uid + "."}), 502
    except (ValueError, RuntimeError, requests.RequestException) as exc:
        return jsonify({"success": False, "error": "Не удалось проверить UID через OK.ru: " + str(exc)}), 502

    try:
        album_response = _okru_signed_request("photos.getAlbums", {
            "fid": uid, "count": "50", "detectTotalCount": "false",
        })
        if isinstance(album_response, dict):
            albums = album_response.get("albums") or album_response.get("items") or []
        elif isinstance(album_response, list):
            albums = album_response
        else:
            albums = []
        if isinstance(albums, dict):
            albums = albums.get("album") or albums.get("items") or []
        if not isinstance(albums, list):
            albums = []

        photo_items = []
        # Личный альбом + до 20 доступных альбомов. Общий лимит одного запуска — 100 фото.
        album_targets = [{"aid": "", "title": "Личные фотографии"}]
        for album in albums[:20]:
            if not isinstance(album, dict):
                continue
            aid = str(album.get("aid") or album.get("id") or "").strip()
            if aid:
                album_targets.append({"aid": aid, "title": str(album.get("title") or album.get("name") or "Альбом")[:120]})
        seen_photo_ids = set()
        for album in album_targets:
            if len(photo_items) >= 100:
                break
            params = {"fid": uid, "count": str(min(100, 100 - len(photo_items))), "detectTotalCount": "false", "mark_as_read": "false"}
            if album["aid"]:
                params["aid"] = album["aid"]
            result = _okru_signed_request("photos.getPhotos", params)
            if isinstance(result, dict):
                photos = result.get("photos") or result.get("items") or []
            elif isinstance(result, list):
                photos = result
            else:
                photos = []
            if isinstance(photos, dict):
                photos = photos.get("photo") or photos.get("items") or []
            if not isinstance(photos, list):
                continue
            for photo in photos:
                if not isinstance(photo, dict):
                    continue
                photo_id = str(photo.get("fid") or photo.get("id") or "").strip()
                if not photo_id or photo_id in seen_photo_ids:
                    continue
                seen_photo_ids.add(photo_id)
                photo_url, url_field = _okru_extract_photo_url(photo)
                photo_items.append({
                    "id": photo_id,
                    "url": photo_url,
                    "url_field": url_field,
                    "caption": str(photo.get("caption") or album["title"])[:500],
                    "album": album["title"],
                    "available_fields": sorted(str(key) for key in photo.keys())[:40],
                })
                if len(photo_items) >= 100:
                    break
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except requests.Timeout:
        return jsonify({"success": False, "error": "OK.ru или CDN не ответил вовремя. Повторите сканирование."}), 504
    except requests.RequestException:
        return jsonify({"success": False, "error": "Не удалось получить фотографии из OK.ru."}), 502
    except RuntimeError as exc:
        return jsonify({"success": False, "error": str(exc)}), 502

    imported, duplicates, skipped, errors = 0, 0, 0, []
    diagnostics = []
    for photo in photo_items:
        source_key = "ok.ru:photo:" + photo["id"]
        diagnostic = {
            "photo_id": photo["id"],
            "caption": photo.get("caption") or "",
            "album": photo.get("album") or "",
            "available_fields": photo.get("available_fields") or [],
        }
        with get_db() as conn:
            exists = conn.execute(
                "SELECT id FROM person_media WHERE person_id=? AND source_key=? LIMIT 1",
                (person_id, source_key),
            ).fetchone()
        if exists:
            duplicates += 1
            diagnostic.update({"status": "duplicate", "reason": "Это фото уже есть в карточке."})
            diagnostics.append(diagnostic)
            continue
        photo_url = str(photo.get("url") or "").strip()
        if not photo_url:
            skipped += 1
            diagnostic.update({
                "status": "skipped_no_url",
                "reason": "В ответе OK.ru не найден URL изображения в известных полях.",
            })
            diagnostics.append(diagnostic)
            continue
        diagnostic["url_field"] = photo.get("url_field") or ""
        try:
            content, extension = _okru_photo_download(photo_url)
            attachment = save_attachment_bytes(
                content, "okru_" + re.sub(r"[^0-9A-Za-z_-]", "_", photo["id"]) + extension,
                investigation_id=active_id, source_tool="okru-people-import",
            )
            with get_db() as conn:
                exists = conn.execute(
                    "SELECT id FROM person_media WHERE person_id=? AND source_key=? LIMIT 1",
                    (person_id, source_key),
                ).fetchone()
                if exists:
                    duplicates += 1
                    diagnostic.update({"status": "duplicate", "reason": "Фото уже было сохранено параллельным импортом."})
                    diagnostics.append(diagnostic)
                    continue
                conn.execute(
                    """INSERT INTO person_media
                       (person_id, attachment_id, media_type, original_name, caption, created_at, source_key)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        person_id, attachment["id"], attachment.get("media_type") or "image",
                        attachment["original_name"], photo["caption"],
                        datetime.now(timezone.utc).isoformat(timespec="seconds"), source_key,
                    ),
                )
            imported += 1
            diagnostic.update({"status": "saved", "reason": "Файл сохранён.", "url_field": photo.get("url_field") or ""})
        except Exception as exc:
            errors.append({"photo_id": photo["id"], "error": str(exc)[:180]})
            diagnostic.update({"status": "download_error", "reason": str(exc)[:180]})
        diagnostics.append(diagnostic)

    history_details = {
        "uid": uid,
        "scanned": len(photo_items),
        "imported": imported,
        "duplicates": duplicates,
        "skipped": skipped,
        "errors": errors,
        "diagnostics": diagnostics[:100],
        "limit": 100,
    }
    with get_db() as conn:
        conn.execute(
            """INSERT INTO person_import_history
               (person_id, platform, import_type, status, summary, details_json, created_at)
               VALUES (?, 'Одноклассники', 'photos', ?, ?, ?, ?)""",
            (
                person_id,
                "partial" if errors or skipped else ("duplicate" if duplicates and not imported else "success"),
                f"Фотографии: найдено {len(photo_items)}, добавлено {imported}, повторов {duplicates}, пропущено {skipped}, ошибок {len(errors)}",
                json.dumps(history_details, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )

    return jsonify({
        "success": True, "uid": uid, "scanned": len(photo_items),
        "imported": imported, "duplicates": duplicates, "skipped": skipped,
        "errors": errors,
        "diagnostics": diagnostics[:100],
        "message": f"Сканирование завершено: добавлено {imported}, уже было {duplicates}, пропущено {skipped}, ошибок {len(errors)}.",
        "limit": 100,
    }), 200


@app.route("/api/okru/test-connection", methods=["POST"])
def api_okru_test_connection():
    """Проверяет сохранённую сессию OK.ru через официальный REST API."""
    required = {
        "OKRU_PUBLIC_KEY": "Public Key",
        "OKRU_ACCESS_TOKEN": "Access Token",
        "OKRU_SESSION_SECRET_KEY": "Session Secret Key",
    }
    missing = [label for key, label in required.items() if not (os.environ.get(key) or "").strip()]
    if missing:
        return jsonify({"success": False, "error": "Не заполнены обязательные поля: " + ", ".join(missing) + "."}), 400

    params = {
        "application_key": os.environ["OKRU_PUBLIC_KEY"].strip(),
        "format": "json",
        "method": "users.getCurrentUser",
        "access_token": os.environ["OKRU_ACCESS_TOKEN"].strip(),
    }
    session_secret = os.environ["OKRU_SESSION_SECRET_KEY"].strip()
    signature_source = "".join(
        f"{key}={params[key]}" for key in sorted(params) if key != "access_token"
    ) + session_secret
    params["sig"] = hashlib.md5(signature_source.encode("utf-8")).hexdigest()

    try:
        response = requests.post(
            "https://api.ok.ru/fb.do",
            data=params,
            timeout=15,
            headers={"User-Agent": "OSINT-Panel/OK.ru-connection-check"},
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout:
        return jsonify({"success": False, "error": "OK.ru не ответил за 15 секунд. Повторите проверку позже."}), 504
    except requests.RequestException:
        return jsonify({"success": False, "error": "Не удалось связаться с API OK.ru. Проверьте интернет-соединение."}), 502
    except ValueError:
        return jsonify({"success": False, "error": "OK.ru вернул ответ в неизвестном формате."}), 502

    if isinstance(payload, dict) and payload.get("error_code"):
        code = payload.get("error_code")
        message = str(payload.get("error_msg") or "API отклонил запрос.")
        safe_messages = {
            102: "Сессия истекла или недействительна. Нужно получить новый Access Token.",
            104: "Неверная подпись запроса. Проверьте Public Key и Session Secret Key.",
            105: "Недостаточно прав приложения для этого метода.",
        }
        return jsonify({
            "success": False,
            "error": safe_messages.get(code, f"OK.ru API вернул ошибку {code}: {message[:240]}"),
            "error_code": code,
        }), 502

    if not isinstance(payload, dict) or not payload.get("uid"):
        return jsonify({"success": False, "error": "OK.ru ответил, но не вернул UID текущего пользователя."}), 502

    return jsonify({
        "success": True,
        "message": "Подключение к OK.ru работает.",
        "account": {
            "uid": str(payload.get("uid") or ""),
            "name": str(payload.get("name") or "").strip(),
            "profile_url": str(payload.get("url_profile") or ""),
        },
    })



def _spiderfoot_local_request():
    return request.remote_addr in {"127.0.0.1", "::1"}







def _corporate_same_origin_write_allowed():
    origin = str(request.headers.get("Origin") or "").strip()
    referer = str(request.headers.get("Referer") or "").strip()
    candidate = origin or referer
    if not candidate:
        return False
    try:
        parsed = urlparse(candidate)
        return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == str(request.host or "").lower()
    except Exception:
        return False


@app.route("/api/corporate-intelligence/manual-tasks/<int:task_id>", methods=["PUT"])
def api_corporate_intelligence_manual_task_update(task_id):
    if not _corporate_same_origin_write_allowed():
        return jsonify({"success": False, "error": "Запрос отклонён: требуется same-origin запрос из интерфейса панели."}), 403
    data = request.get_json(silent=True) or {}
    status = str(data.get("status") or "").strip()
    try:
        updated = update_manual_task_status(task_id, status)
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    if not updated:
        return jsonify({"success": False, "error": "Задача не найдена."}), 404
    return jsonify({"success": True, "task_id": task_id, "status": status})







@app.route("/api/corporate-intelligence/findings/<int:finding_id>/verification", methods=["POST"])
def api_corporate_finding_verify(finding_id):
    """Record an analyst's explicit verification with a cited manufacturer or registry source."""
    if not _corporate_same_origin_write_allowed():
        return jsonify({"success": False, "error": "Запрос отклонён: требуется same-origin запрос из интерфейса панели."}), 403
    data = request.get_json(silent=True) or {}
    try:
        updated = verify_corporate_finding(
            finding_id, data.get("basis"), data.get("source_name"),
            data.get("source_url"), data.get("evidence_text"),
        )
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    if not updated:
        return jsonify({"success": False, "error": "Запись не найдена."}), 404
    return jsonify({"success": True, "finding_id": finding_id,
                    "verification_status": "manufacturer_verified" if data.get("basis") == "manufacturer" else "registry_verified",
                    "message": "Подтверждение и первоисточник сохранены в SQLite."})


@app.route("/api/data-center/corporate-companies", methods=["GET"])
def api_data_center_corporate_companies():
    """Expose Corporate Intelligence company records in the shared Data Center."""
    try:
        query = str(request.args.get("q") or "").strip()
        items = list_corporate_companies(query=query or None, limit=request.args.get("limit", 200))
        return jsonify({"success": True, "items": items, "count": len(items)})
    except Exception:
        app.logger.exception("Data Center corporate company list failed")
        return jsonify({"success": False, "error": "Не удалось загрузить корпоративные досье."}), 500


@app.route("/api/data-center/kamiteka/export.pdf", methods=["GET"])
def api_data_center_kamiteka_export_pdf():
    """Idempotently load partner-scope research modules and export the complete KAMITEKA dossier."""
    loaders = (
        load_kamiteka_partner_seed,
        load_kamiteka_contact_seed,
        load_kamiteka_profile_seed,
        load_kamiteka_partner_verification_seed,
        load_kamiteka_partner_network_supplement,
        load_kamiteka_manufacturer_side_confirmation,
        load_kamiteka_volter_address_registry_refresh,
        load_kamiteka_lemans_manufacturer_contacts_commercial_footprint,
        load_kamiteka_volter_corporate_link_refresh,
        load_kamiteka_tigemma_thunderlaser_refresh,
        load_kamiteka_five_brand_partner_primary_source_crosscheck,
        load_kamiteka_five_brand_secondary_source_followup,
        load_kamiteka_five_brand_market_channel_refresh,
        load_kamiteka_client_partner_assignment_refresh,
        load_kamiteka_brand_project_claims_refresh,
        load_kamiteka_individual_installation_detail_review,
        load_kamiteka_bochu_baltic_channel_crosscheck,
        load_kamiteka_bochu_channel_market_context,
        load_kamiteka_sherlock_query_log,
        load_kamiteka_brand_scope_followup,
        load_kamiteka_partner_network_completion,
        load_kamiteka_manufacturer_directory_brand_relationship_refresh,
        load_kamiteka_homepage_partner_claims,
        load_kamiteka_independent_channel_expansion,
        load_kamiteka_independent_media_and_channel_followup,
        load_kamiteka_ip_domain_infrastructure,
    )
    module_results = []
    for loader in loaders:
        try:
            module_results.append({"module": loader.__name__, **(loader() or {})})
        except Exception as exc:
            app.logger.exception("KAMITEKA dossier module failed: %s", loader.__name__)
            module_results.append({"module": loader.__name__, "status": "error", "error": str(exc)[:300]})
    try:
        candidates = list_corporate_companies(query="KAMITEKA", limit=20)
        if not candidates:
            return jsonify({"success": False, "error": "В SQLite пока нет досье KAMITEKA.", "modules": module_results}), 404
        company = next((item for item in candidates
                        if "KAMITEKA" in str(item.get("canonical_name") or "").upper()
                        or "KAMITEKA" in str(item.get("brand_name") or "").upper()), candidates[0])
        dossier = get_corporate_company_dossier(company["id"])
        if not dossier:
            return jsonify({"success": False, "error": "Досье KAMITEKA не удалось прочитать из SQLite.", "modules": module_results}), 404
        from db.corporate_pdf_export import build_kamiteka_executive_pdf
        pdf_stream = build_kamiteka_executive_pdf(dossier)
        response = send_file(
            pdf_stream,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="KAMITEKA_Partner_Intelligence_Report.pdf",
            max_age=0,
        )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Dossier-Findings"] = str((dossier.get("counts") or {}).get("findings", 0))
        response.headers["X-Dossier-Evidence"] = str((dossier.get("counts") or {}).get("evidence", 0))
        response.headers["X-Dossier-Runs"] = str((dossier.get("counts") or {}).get("runs", 0))
        response.headers["X-Dossier-Module-Errors"] = str(sum(1 for item in module_results if item.get("status") == "error"))
        return response
    except Exception:
        app.logger.exception("KAMITEKA PDF export failed")
        return jsonify({"success": False, "error": "Не удалось сформировать PDF из локальной SQLite-базы."}), 500


@app.route("/api/data-center/corporate-companies/<company_id>", methods=["GET"])
def api_data_center_corporate_company(company_id):
    """Read one corporate dossier from the same SQLite database."""
    if not re.fullmatch(r"[a-f0-9]{24}", str(company_id or "")):
        return jsonify({"success": False, "error": "Некорректный идентификатор компании."}), 400
    try:
        dossier = get_corporate_company_dossier(company_id)
        if dossier is None:
            return jsonify({"success": False, "error": "Корпоративное досье не найдено."}), 404
        return jsonify({"success": True, "company": dossier})
    except Exception:
        app.logger.exception("Data Center corporate dossier read failed")
        return jsonify({"success": False, "error": "Не удалось открыть корпоративное досье."}), 500




@app.route("/api/corporate-intelligence/companies/<company_id>/enrich-profile", methods=["POST"])
def api_corporate_intelligence_enrich_profile(company_id):
    """Enrich an existing company profile with bounded public sources and persist evidence."""
    if not _corporate_same_origin_write_allowed():
        return jsonify({"success": False, "error": "Запрос отклонён: требуется same-origin запрос из интерфейса панели."}), 403
    if not re.fullmatch(r"[a-f0-9]{24}", str(company_id or "")):
        return jsonify({"success": False, "error": "Некорректный идентификатор компании."}), 400
    dossier = get_corporate_company_dossier(company_id)
    if not dossier:
        return jsonify({"success": False, "error": "Корпоративное досье не найдено."}), 404
    current = dossier.get("profile") if isinstance(dossier.get("profile"), dict) else {}
    company_name = str(dossier.get("legal_name") or dossier.get("canonical_name") or "").strip()
    if not company_name:
        return jsonify({"success": False, "error": "В досье отсутствует название юридического лица."}), 400
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        result = enrich_company_profile(
            company_name,
            identity=current,
            website=dossier.get("website") or current.get("website")
        )
        report = {
            "run_id": "profile-enrichment-" + uuid.uuid4().hex[:20],
            "company": company_name,
            "name_variants": dossier.get("aliases") or [company_name],
            "identity": result["identity"],
            "discovered_domain": dossier.get("website") or result["identity"].get("website"),
            "scope": "profile_enrichment",
            "status": "completed" if result["sources"] else "partial",
            "started_at": started,
            "summary": {
                "research_scope": "automatic_company_profile_enrichment",
                "sources_checked": result["sources_checked"],
                "sources_successful": len(result["sources"]),
                "fields_added": result["fields_added"],
                "errors": result["errors"],
                "note": "Сведения объединены консервативно: существующие значения не перезаписываются автоматически. Каждый новый атрибут связан с источником; агрегатор не приравнивается к первичному реестру."
            },
            "methodology": "Public-source profile enrichment; exact-name matching only for registry candidates; field-level provenance retained.",
            "sources": result["sources"]
        }
        saved = save_research_report(report)
        refreshed = get_corporate_company_dossier(company_id)
        return jsonify({
            "success": True,
            "saved": saved,
            "company": refreshed,
            "sources_checked": result["sources_checked"],
            "sources_successful": len(result["sources"]),
            "fields_added": result["fields_added"],
            "errors": result["errors"]
        })
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        app.logger.exception("Corporate profile enrichment failed for %s", company_id)
        return jsonify({"success": False, "error": "Не удалось дополнить профиль компании. Подробности записаны в журнал сервера."}), 500


@app.route("/api/corporate-intelligence/seed-kamiteka-partners", methods=["GET"])
def api_corporate_intelligence_seed_kamiteka_partners():
    """Ensure the curated KAMITEKA partner dossier exists in the active SQLite DB."""
    try:
        seed_result = load_kamiteka_partner_seed()
        report = get_research_run("kamiteka-partners-20261227")
        if report is None:
            return jsonify({"success": False, "error": "Seed-запуск не найден после сохранения.", "seed": seed_result}), 500
        return jsonify({"success": True, "seed": seed_result, "report": report})
    except Exception as exc:
        app.logger.exception("KAMITEKA partner seed endpoint failed")
        return jsonify({"success": False, "error": "Не удалось записать досье KAMITEKA в активную SQLite БД: " + str(exc)[:500]}), 500


@app.route("/api/corporate-intelligence/research-runs", methods=["POST"])
def api_corporate_intelligence_research_save():
    if not _corporate_same_origin_write_allowed():
        return jsonify({"success": False, "error": "Запрос отклонён: требуется same-origin запрос из интерфейса панели."}), 403
    if request.content_length and request.content_length > 12 * 1024 * 1024:
        return jsonify({"success": False, "error": "Отчёт превышает лимит 12 МБ."}), 413
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Ожидается JSON-объект отчёта."}), 400
    sources = data.get("sources")
    if not isinstance(sources, list) or len(sources) > 100:
        return jsonify({"success": False, "error": "Некорректный список источников."}), 400
    try:
        saved = save_research_report(data)
    except (ValueError, TypeError) as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except Exception:
        app.logger.exception("Corporate Intelligence report persistence failed")
        return jsonify({"success": False, "error": "Не удалось сохранить исследование в SQLite."}), 500
    return jsonify({"success": True, **saved})


@app.route("/api/corporate-intelligence/research-runs", methods=["GET"])
def api_corporate_intelligence_research_list():
    query = str(request.args.get("q") or "").strip()
    try:
        return jsonify({"success": True, "runs": list_research_runs(limit=50, query=query or None)})
    except Exception:
        app.logger.exception("Corporate Intelligence research history read failed")
        return jsonify({"success": False, "error": "Не удалось прочитать историю исследований."}), 500


@app.route("/api/corporate-intelligence/research-runs/<run_id>", methods=["GET"])
def api_corporate_intelligence_research_get(run_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", str(run_id or "")):
        return jsonify({"success": False, "error": "Некорректный идентификатор исследования."}), 400
    report = get_research_run(run_id)
    if report is None:
        return jsonify({"success": False, "error": "Исследование не найдено."}), 404
    return jsonify({"success": True, "report": report})



@app.route("/api/corporate-intelligence/state", methods=["GET"])
def api_corporate_intelligence_state_get():
    return jsonify({"success": True, "state": get_corporate_state()})


@app.route("/api/corporate-intelligence/state", methods=["PUT"])
def api_corporate_intelligence_state_put():
    if request.content_length and request.content_length > 5 * 1024 * 1024:
        return jsonify({"success": False, "error": "Размер данных превышает 5 МБ."}), 413
    data = request.get_json(silent=True) or {}
    companies = data.get("companies")
    relations = data.get("relations")
    if not isinstance(companies, list) or not isinstance(relations, list):
        return jsonify({"success": False, "error": "Ожидаются массивы companies и relations."}), 400
    if len(companies) > 2000 or len(relations) > 10000:
        return jsonify({"success": False, "error": "Превышен допустимый размер портфеля."}), 413
    for company in companies:
        if not isinstance(company, dict) or not str(company.get("name") or "").strip():
            return jsonify({"success": False, "error": "Каждая компания должна иметь название."}), 400
        if len(str(company.get("name") or "")) > 160 or len(str(company.get("notes") or "")) > 2000:
            return jsonify({"success": False, "error": "Поле компании превышает допустимую длину."}), 400
    for relation in relations:
        if not isinstance(relation, dict) or not relation.get("a") or not relation.get("b"):
            return jsonify({"success": False, "error": "Некорректная деловая связь."}), 400
        source_url = str(relation.get("url") or "").strip()
        parsed_source = urlparse(source_url)
        if parsed_source.scheme not in {"http", "https"} or not parsed_source.netloc:
            return jsonify({"success": False, "error": "Источник должен быть публичным HTTP(S)-адресом."}), 400
        if len(source_url) > 2048 or len(str(relation.get("evidence") or "")) > 1500:
            return jsonify({"success": False, "error": "Источник или описание связи слишком длинные."}), 400
    updated_at = save_corporate_state({"companies": companies, "relations": relations})
    return jsonify({"success": True, "updated_at": updated_at})







@app.route("/api/corporate-intelligence/ted-search", methods=["GET"])
def api_corporate_intelligence_ted_search():
    """Search public EU TED procurement notices for a company as buyer or tenderer."""
    company = str(request.args.get("q") or "").strip()
    if len(company) < 2 or len(company) > 120:
        return jsonify({"success": False, "error": "Введи название компании длиной от 2 до 120 символов."}), 400

    endpoint = "https://api.ted.europa.eu/v3/notices/search"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0",
    }
    fields = [
        "publication-number", "notice-type", "publication-date", "notice-title",
        "buyer-name", "buyer-country", "organisation-name-tenderer",
        "organisation-identifier-tenderer", "links",
    ]

    def first_text(value):
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, list):
            return next((str(item).strip() for item in value if item), "")
        if isinstance(value, dict):
            for lang in ("eng", "en", "lit", "pol", "deu", "fra"):
                item = value.get(lang)
                if isinstance(item, list) and item:
                    return str(item[0]).strip()
                if isinstance(item, str) and item.strip():
                    return item.strip()
            for item in value.values():
                if isinstance(item, list) and item:
                    return str(item[0]).strip()
                if isinstance(item, str) and item.strip():
                    return item.strip()
        return ""

    searches = [
        ("organisation-name-tenderer", "Потенциальный поставщик / участник торгов"),
        ("buyer-name", "Потенциальный заказчик"),
    ]
    results, seen, errors = [], set(), []
    for field, role in searches:
        body = {
            "query": field + '~"' + company.replace('"', " ") + '"',
            "fields": fields,
            "page": 1,
            "limit": 25,
            "scope": "ALL",
            "paginationMode": "PAGE_NUMBER",
            "checkQuerySyntax": False,
        }
        try:
            response = requests.post(endpoint, json=body, headers=headers, timeout=(5, 35))
            response.raise_for_status()
            payload = response.json()
            notices = payload.get("notices") if isinstance(payload, dict) else None
            if not isinstance(notices, list):
                raise ValueError("TED вернул ответ без списка notices")
            for notice in notices:
                if not isinstance(notice, dict):
                    continue
                number = str(notice.get("publication-number") or "").strip()
                if not number:
                    continue
                key = (number, role)
                if key in seen:
                    continue
                seen.add(key)
                buyer = first_text(notice.get("buyer-name"))
                tenderer = first_text(notice.get("organisation-name-tenderer"))
                title = first_text(notice.get("notice-title")) or ("Закупка TED " + number)
                links = notice.get("links") if isinstance(notice.get("links"), dict) else {}
                url = "https://ted.europa.eu/en/notice/-/detail/" + number
                if isinstance(links.get("html"), str) and links.get("html").startswith("https://"):
                    url = links["html"]
                results.append({
                    "title": title[:500],
                    "url": url,
                    "publication_number": number,
                    "published_at": str(notice.get("publication-date") or "")[:40],
                    "notice_type": str(notice.get("notice-type") or "")[:80],
                    "buyer": buyer[:300],
                    "tenderer": tenderer[:300],
                    "role": role,
                    "description": "Роль в записи TED: " + role + ". Заказчик: " + (buyer or "не указан") + ". Участник/поставщик: " + (tenderer or "не указан"),
                    "source": "TED — Tenders Electronic Daily",
                    "status": "candidate",
                })
        except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
            app.logger.warning("TED company search failed for %s: %s", field, type(exc).__name__)
            errors.append(role + ": " + type(exc).__name__)

    if errors and not results and len(errors) == len(searches):
        return jsonify({"success": False, "error": "Поиск TED временно недоступен. " + "; ".join(errors)}), 502

    return jsonify({
        "success": True,
        "query": company,
        "source": "TED Search API",
        "count": len(results),
        "partial": bool(errors),
        "warnings": errors,
        "results": results,
        "note": "TED отражает опубликованные закупочные уведомления и роли заказчика/участника торгов. Это не полный список клиентов или поставщиков и не доказательство действующего коммерческого контракта.",
    })







@app.route("/api/corporate-intelligence/latvia-registry", methods=["GET"])
def api_corporate_intelligence_latvia_registry():
    """Search Latvia's official Enterprise Register open-data datastore (CKAN)."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название компании длиной от 2 до 120 символов."}), 400
    endpoint = "https://data.gov.lv/dati/api/3/action/datastore_search"
    resource_id = "25e80bf3-f107-4ab4-89ef-251b5b9374e9"
    try:
        response = requests.get(
            endpoint,
            params={"resource_id": resource_id, "q": query, "limit": 25},
            headers={"Accept": "application/json", "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"},
            timeout=(5, 30),
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise ValueError("Latvian CKAN API returned an unsuccessful response")
        result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
        records = result.get("records") if isinstance(result.get("records"), list) else []
        results = []
        for record in records:
            if not isinstance(record, dict):
                continue
            name = str(record.get("name") or record.get("company_name") or record.get("title") or "").strip()
            code = str(record.get("regcode") or record.get("registration_number") or "").strip()
            if not name and not code:
                continue
            results.append({
                "name": name[:300] or ("Регистрационная запись " + code),
                "title": name[:300] or ("Регистрационная запись " + code),
                "company_number": code,
                "jurisdiction_code": "lv",
                "country": "Latvia",
                "legal_form": str(record.get("type_text") or record.get("legal_form") or "")[:160],
                "status": str(record.get("status") or record.get("closed") or "")[:120],
                "incorporation_date": str(record.get("registered") or record.get("registration_date") or "")[:40],
                "address": str(record.get("address") or "")[:500],
                "url": "https://info.ur.gov.lv/#/data-search",
                "source": "Latvian Enterprise Register — Uzņēmumu reģistrs / data.gov.lv",
                "source_note": "Официальный открытый набор коммерческого регистра Латвии; сверяй найденную запись в первичном реестре.",
            })
        return jsonify({
            "success": True, "query": query, "source": "Latvian Enterprise Register open data",
            "count": len(results), "results": results,
            "note": "Публичный набор данных государственного регистра Латвии. Для текущих и исторических юридических фактов проверь официальный информационный портал.",
        })
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        app.logger.warning("Latvian Enterprise Register search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Открытый реестр компаний Латвии временно недоступен."}), 502



@app.route("/api/corporate-intelligence/lithuania-registry", methods=["GET"])
def api_corporate_intelligence_lithuania_registry():
    """Search Lithuania's official JAR open-data dataset (Registru Centras via data.gov.lt)."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название компании длиной от 2 до 120 символов."}), 400

    endpoint = "https://get.data.gov.lt/datasets/gov/rc/jar/iregistruoti/JuridinisAsmuo"
    headers = {"Accept": "application/json", "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"}
    # Search by the distinctive final word as well as the full input: legal names
    # in JAR often include a translated legal-form prefix (e.g. MB / mažoji bendrija).
    tokens = re.findall(r"[0-9A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž-]{2,}", query)
    terms = [query]
    if tokens and tokens[-1].casefold() != query.casefold():
        terms.append(tokens[-1])
    results, seen = [], set()
    errors = []
    for term in terms[:2]:
        try:
            response = requests.get(
                endpoint,
                params={
                    "ja_pavadinimas._contains": term,
                    "_limit": 15,
                    "_select": "ja_kodas,ja_pavadinimas,pilnas_adresas,reg_data,isreg_data,stat_data",
                },
                headers=headers,
                timeout=(5, 25),
            )
            response.raise_for_status()
            payload = response.json()
            rows = payload.get("_data") if isinstance(payload, dict) else None
            if not isinstance(rows, list):
                raise ValueError("JAR вернул неожиданный формат")
            for item in rows:
                if not isinstance(item, dict):
                    continue
                code = str(item.get("ja_kodas") or "").strip()
                name = str(item.get("ja_pavadinimas") or "").strip()
                key = code or name.casefold()
                if not name or key in seen:
                    continue
                seen.add(key)
                deregistered = item.get("isreg_data")
                results.append({
                    "name": name[:300],
                    "title": name[:300],
                    "company_number": code,
                    "jurisdiction_code": "lt",
                    "country": "Lithuania",
                    "address": str(item.get("pilnas_adresas") or "")[:500],
                    "incorporation_date": str(item.get("reg_data") or "")[:40],
                    "deregistration_date": str(deregistered or "")[:40],
                    "status": "deregistered" if deregistered else "recorded in register; verify current status",
                    "url": "https://www.registrucentras.lt/jar/p/index.php" if code else "https://data.gov.lt/datasets/1484/",
                    "source": "Lithuanian Register of Legal Entities (JAR) — Registrų centras / data.gov.lt",
                    "source_note": "Официальный открытый набор JAR; обновляется по графику набора данных. Проверь актуальный статус в первичном реестре.",
                })
        except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
            app.logger.warning("Lithuanian JAR search failed: %s", type(exc).__name__)
            errors.append(type(exc).__name__)

    if errors and not results and len(errors) == len(terms[:2]):
        return jsonify({"success": False, "error": "Официальный открытый реестр Литвы временно недоступен."}), 502
    return jsonify({
        "success": True, "query": query, "source": "Lithuanian JAR / Registrų centras",
        "count": len(results), "partial": bool(errors), "warnings": errors,
        "results": results,
        "note": "Это записи официального открытого набора JAR. Данные могут обновляться с задержкой; отсутствие совпадения не доказывает отсутствие регистрации.",
    })


@app.route("/api/corporate-intelligence/opencorporates-search", methods=["GET"])
def api_corporate_intelligence_opencorporates_search():
    """Search OpenCorporates when the operator has configured an API token."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название компании длиной от 2 до 120 символов."}), 400
    token = str(os.environ.get("OPENCORPORATES_API_TOKEN") or "").strip()
    if not token:
        return jsonify({
            "success": False,
            "configured": False,
            "error": "Не задан OPENCORPORATES_API_TOKEN. Получи API-токен OpenCorporates и добавь его в переменные окружения OSINT Panel.",
        }), 503
    try:
        response = requests.get(
            "https://api.opencorporates.com/v0.4/companies/search",
            params={"q": query, "per_page": 20, "order": "score"},
            headers={"Accept": "application/json", "X-API-TOKEN": token, "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"},
            timeout=(5, 25),
        )
        response.raise_for_status()
        payload = response.json()
        root = payload.get("results") if isinstance(payload, dict) else {}
        companies = root.get("companies") if isinstance(root, dict) else []
        results = []
        for wrapper in companies if isinstance(companies, list) else []:
            company = wrapper.get("company") if isinstance(wrapper, dict) else None
            if not isinstance(company, dict):
                continue
            jurisdiction = str(company.get("jurisdiction_code") or "")
            number = str(company.get("company_number") or "")
            url = str(company.get("opencorporates_url") or "")
            results.append({
                "name": str(company.get("name") or "")[:300],
                "title": str(company.get("name") or "")[:300],
                "company_number": number,
                "jurisdiction_code": jurisdiction,
                "country": str(company.get("jurisdiction_code") or "")[:40],
                "status": str(company.get("current_status") or ""),
                "incorporation_date": str(company.get("incorporation_date") or "")[:40],
                "address": str(company.get("registered_address_in_full") or "")[:500],
                "url": url if url.startswith("https://") else "",
                "source": "OpenCorporates",
                "source_note": "Агрегатор корпоративных записей с указанием источников; сверяй запись с национальным реестром.",
            })
        return jsonify({
            "success": True, "query": query, "source": "OpenCorporates",
            "count": len(results), "results": results,
            "note": "Совпадения — кандидаты на идентификацию. Юрисдикцию и номер компании необходимо сверить с национальным реестром.",
        })
    except requests.RequestException as exc:
        app.logger.warning("OpenCorporates search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "OpenCorporates API временно недоступен или отклонил запрос."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("OpenCorporates response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать ответ OpenCorporates."}), 502



@app.route("/api/corporate-intelligence/company-search", methods=["GET"])
def api_corporate_intelligence_company_search():
    """Search public Wikidata company records; never infer legal identity from name alone."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название длиной от 2 до 120 символов."}), 400
    try:
        search_response = requests.get(
            "https://www.wikidata.org/w/api.php",
            params={
                "action": "wbsearchentities", "search": query,
                "language": "ru", "uselang": "ru", "type": "item",
                "limit": 10, "format": "json",
            },
            headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0 (public company research)"},
            timeout=(5, 15),
        )
        search_response.raise_for_status()
        search_data = search_response.json()
        hits = search_data.get("search") if isinstance(search_data, dict) else []
        ids = [str(item.get("id")) for item in hits if isinstance(item, dict) and re.fullmatch(r"Q[0-9]+", str(item.get("id") or ""))]
        entities = {}
        if ids:
            entity_response = requests.get(
                "https://www.wikidata.org/w/api.php",
                params={
                    "action": "wbgetentities", "ids": "|".join(ids),
                    "props": "labels|descriptions|claims|sitelinks",
                    "languages": "ru|en", "format": "json",
                },
                headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0 (public company research)"},
                timeout=(5, 20),
            )
            entity_response.raise_for_status()
            payload = entity_response.json()
            entities = payload.get("entities") if isinstance(payload, dict) else {}
        # Resolve only public Wikidata labels for corporate profile attributes;
        # this is contextual enrichment, not independent legal verification.
        reference_properties = ("P17", "P159", "P452", "P112", "P127", "P749", "P355", "P169", "P1454")
        reference_ids = set()
        for entity in (entities.values() if isinstance(entities, dict) else []):
            claims = entity.get("claims") if isinstance(entity, dict) else {}
            for property_id in reference_properties:
                for claim in claims.get(property_id, [])[:8] if isinstance(claims.get(property_id), list) else []:
                    try:
                        value = claim["mainsnak"]["datavalue"]["value"]
                        qid = str(value.get("id") or "") if isinstance(value, dict) else ""
                        if re.fullmatch(r"Q[0-9]+", qid):
                            reference_ids.add(qid)
                    except (KeyError, TypeError):
                        continue
        reference_entities = {}
        if reference_ids:
            try:
                reference_response = requests.get(
                    "https://www.wikidata.org/w/api.php",
                    params={"action": "wbgetentities", "ids": "|".join(sorted(reference_ids)[:50]),
                            "props": "labels", "languages": "ru|en", "format": "json"},
                    headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0 (public company research)"},
                    timeout=(5, 15),
                )
                reference_response.raise_for_status()
                reference_payload = reference_response.json()
                reference_entities = reference_payload.get("entities") if isinstance(reference_payload, dict) else {}
            except (requests.RequestException, ValueError, TypeError):
                reference_entities = {}
        def wikidata_claim_labels(claims, property_id, limit=8):
            values = []
            for claim in claims.get(property_id, [])[:limit] if isinstance(claims.get(property_id), list) else []:
                try:
                    value = claim["mainsnak"]["datavalue"]["value"]
                    if isinstance(value, dict) and value.get("id"):
                        ref_id = str(value["id"])
                        ref_entity = reference_entities.get(ref_id, {}) if isinstance(reference_entities, dict) else {}
                        labels = ref_entity.get("labels") if isinstance(ref_entity, dict) else {}
                        label = (labels.get("ru") or labels.get("en") or {}).get("value") if isinstance(labels, dict) else ""
                        if label and label not in values:
                            values.append(str(label)[:180])
                except (KeyError, TypeError):
                    continue
            return values
        results = []
        for hit in hits:
            if not isinstance(hit, dict):
                continue
            qid = str(hit.get("id") or "")
            entity = entities.get(qid) if isinstance(entities, dict) else {}
            entity = entity if isinstance(entity, dict) else {}
            labels = entity.get("labels") if isinstance(entity.get("labels"), dict) else {}
            descriptions = entity.get("descriptions") if isinstance(entity.get("descriptions"), dict) else {}
            label = (labels.get("ru") or labels.get("en") or {}).get("value") or hit.get("label") or qid
            description = (descriptions.get("ru") or descriptions.get("en") or {}).get("value") or hit.get("description") or ""
            claims = entity.get("claims") if isinstance(entity.get("claims"), dict) else {}
            instance_ids = []
            for claim in claims.get("P31", [])[:12] if isinstance(claims.get("P31"), list) else []:
                try:
                    instance_id = str(claim["mainsnak"]["datavalue"]["value"]["id"])
                    if re.fullmatch(r"Q[0-9]+", instance_id):
                        instance_ids.append(instance_id)
                except (KeyError, TypeError):
                    continue
            organization_classes = {
                "Q43229": "организация", "Q4830453": "предприятие",
                "Q783794": "компания", "Q891723": "публичная компания",
                "Q1589009": "частная компания", "Q167037": "корпорация",
                "Q1762059": "компания с ограниченной ответственностью",
            }
            matched_classes = [organization_classes[x] for x in instance_ids if x in organization_classes]
            websites = []
            for claim in claims.get("P856", [])[:5] if isinstance(claims.get("P856"), list) else []:
                try:
                    website = str(claim["mainsnak"]["datavalue"]["value"]).strip()
                    parsed = urlparse(website)
                    if parsed.scheme in {"http", "https"} and parsed.netloc and website not in websites:
                        websites.append(website[:500])
                except (KeyError, TypeError):
                    continue
            sitelinks = entity.get("sitelinks") if isinstance(entity.get("sitelinks"), dict) else {}
            wiki = sitelinks.get("enwiki") or sitelinks.get("ruwiki") or {}
            inception = ""
            for claim in claims.get("P571", [])[:1] if isinstance(claims.get("P571"), list) else []:
                try:
                    inception = str(claim["mainsnak"]["datavalue"]["value"].get("time") or "")[:20]
                    inception = inception.lstrip("+").split("T", 1)[0].replace("-00-00", "").replace("-00", "")
                except (KeyError, TypeError, AttributeError):
                    continue
            results.append({
                "id": qid,
                "name": str(label)[:180],
                "description": str(description)[:500],
                "wikidata_url": "https://www.wikidata.org/wiki/" + qid,
                "wikipedia_url": "https://en.wikipedia.org/wiki/" + quote(str(wiki.get("title"))) if wiki.get("title") else "",
                "websites": websites,
                "country": wikidata_claim_labels(claims, "P17", 3),
                "headquarters": wikidata_claim_labels(claims, "P159", 3),
                "industry": wikidata_claim_labels(claims, "P452", 8),
                "founded": inception,
                "founders": wikidata_claim_labels(claims, "P112", 5),
                "owned_by": wikidata_claim_labels(claims, "P127", 5),
                "parent_organizations": wikidata_claim_labels(claims, "P749", 5),
                "subsidiaries": wikidata_claim_labels(claims, "P355", 8),
                "public_executives": wikidata_claim_labels(claims, "P169", 3),
                "legal_form": wikidata_claim_labels(claims, "P1454", 3),
                "instance_of": instance_ids,
                "entity_kind": matched_classes[0] if matched_classes else "не классифицировано как компания/организация",
                "likely_organization": bool(matched_classes),
                "source": "Wikidata",
                "source_note": "Профиль Wikidata — вторичный контекст и отправная точка; юридические сведения и актуальность сверяй с официальным реестром.",
            })
        return jsonify({"success": True, "query": query, "source": "Wikidata", "count": len(results), "results": results})
    except requests.RequestException as exc:
        app.logger.warning("Corporate company search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Публичный источник Wikidata временно недоступен."}), 502
    except (ValueError, TypeError) as exc:
        app.logger.warning("Corporate company search returned invalid data: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать ответ публичного источника."}), 502



@app.route("/api/corporate-intelligence/lei-search", methods=["GET"])
def api_corporate_intelligence_lei_search():
    """Search the public GLEIF Global LEI Index for registered legal entities."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название длиной от 2 до 120 символов."}), 400
    try:
        response = requests.get(
            "https://api.gleif.org/api/v1/lei-records",
            params={"filter[entity.legalName]": query, "page[number]": 1, "page[size]": 10},
            headers={"Accept": "application/vnd.api+json",
                     "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"},
            timeout=(5, 20),
        )
        response.raise_for_status()
        payload = response.json()
        records = payload.get("data") if isinstance(payload, dict) else []
        results = []
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict):
                continue
            attrs = record.get("attributes") if isinstance(record.get("attributes"), dict) else {}
            entity = attrs.get("entity") if isinstance(attrs.get("entity"), dict) else {}
            registration = attrs.get("registration") if isinstance(attrs.get("registration"), dict) else {}
            legal_name = entity.get("legalName") if isinstance(entity.get("legalName"), dict) else {}
            legal_address = entity.get("legalAddress") if isinstance(entity.get("legalAddress"), dict) else {}
            legal_form = entity.get("legalForm") if isinstance(entity.get("legalForm"), dict) else {}
            address_lines = legal_address.get("addressLines") if isinstance(legal_address.get("addressLines"), list) else []
            results.append({
                "lei": str(record.get("id") or ""),
                "name": str(legal_name.get("name") or "")[:250],
                "country": str(legal_address.get("country") or "")[:10],
                "city": str(legal_address.get("city") or "")[:120],
                "address": ", ".join(str(x)[:120] for x in address_lines[:3]),
                "legal_form": str(legal_form.get("name") or "")[:120],
                "entity_status": str(entity.get("status") or ""),
                "registration_status": str(registration.get("status") or ""),
                "initial_registration_date": str(registration.get("initialRegistrationDate") or ""),
                "last_update": str(registration.get("lastUpdateDate") or ""),
                "lei_url": "https://www.gleif.org/en/lei/search/" + str(record.get("id") or ""),
                "api_url": "https://api.gleif.org/api/v1/lei-records/" + str(record.get("id") or ""),
                "source": "GLEIF Global LEI Index",
                "source_note": "Запись LEI подтверждает наличие записи в глобальном индексе, но не заменяет проверку национального реестра и актуальных документов.",
            })
        meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
        pagination = meta.get("pagination") if isinstance(meta.get("pagination"), dict) else {}
        return jsonify({"success": True, "query": query, "source": "GLEIF", "count": len(results),
                        "total": pagination.get("total"), "results": results})
    except requests.RequestException as exc:
        app.logger.warning("Corporate GLEIF search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Реестр GLEIF временно недоступен."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("Corporate GLEIF response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать ответ реестра GLEIF."}), 502



@app.route("/api/corporate-intelligence/lei-relations", methods=["GET"])
def api_corporate_intelligence_lei_relations():
    """Retrieve GLEIF-reported direct parent and child legal entities for one LEI."""
    lei = str(request.args.get("lei") or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{20}", lei):
        return jsonify({"success": False, "error": "Укажи корректный 20-символьный LEI."}), 400

    def parse_records(payload):
        parsed = []
        records = payload.get("data") if isinstance(payload, dict) else []
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict):
                continue
            attrs = record.get("attributes") if isinstance(record.get("attributes"), dict) else {}
            entity = attrs.get("entity") if isinstance(attrs.get("entity"), dict) else {}
            legal_name = entity.get("legalName") if isinstance(entity.get("legalName"), dict) else {}
            legal_address = entity.get("legalAddress") if isinstance(entity.get("legalAddress"), dict) else {}
            parsed.append({
                "lei": str(record.get("id") or ""),
                "name": str(legal_name.get("name") or record.get("id") or "")[:250],
                "country": str(legal_address.get("country") or "")[:10],
                "status": str(entity.get("status") or ""),
                "api_url": "https://api.gleif.org/api/v1/lei-records/" + str(record.get("id") or ""),
            })
        return parsed

    headers = {"Accept": "application/vnd.api+json",
               "User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"}
    output = {"parents": [], "children": []}
    try:
        for direction, filter_name in (("parents", "owns"), ("children", "ownedBy")):
            response = requests.get(
                "https://api.gleif.org/api/v1/lei-records",
                params={"filter[" + filter_name + "]": lei, "page[number]": 1, "page[size]": 20},
                headers=headers, timeout=(5, 20),
            )
            if response.status_code == 404:
                continue
            response.raise_for_status()
            output[direction] = parse_records(response.json())
        return jsonify({"success": True, "lei": lei, **output,
                        "source": "GLEIF Level 2 relationship data",
                        "note": "Отражаются только отношения консолидации, сообщённые в GLEIF; это не полный список акционеров, поставщиков или коммерческих партнёров."})
    except requests.RequestException as exc:
        app.logger.warning("Corporate GLEIF relationship lookup failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Данные о корпоративной структуре GLEIF временно недоступны."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("Corporate GLEIF relationship response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать сведения о корпоративной структуре."}), 502




@app.route("/api/corporate-intelligence/sec-financials", methods=["GET"])
def api_corporate_intelligence_sec_financials():
    """Extract comparable annual USD metrics from SEC standard XBRL company facts."""
    cik_raw = str(request.args.get("cik") or "").strip()
    if not re.fullmatch(r"[0-9]{1,10}", cik_raw):
        return jsonify({"success": False, "error": "Укажи CIK из 1–10 цифр."}), 400
    cik = cik_raw.zfill(10)
    annual_forms = {"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"}
    metric_specs = {
        "revenue": {
            "label": "Выручка",
            "tags": {
                "us-gaap": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet", "SalesRevenueGoodsNet"],
                "ifrs-full": ["Revenue", "RevenueFromContractsWithCustomers"],
            },
            "duration": True,
        },
        "net_income": {
            "label": "Чистая прибыль",
            "tags": {"us-gaap": ["NetIncomeLoss", "ProfitLoss"], "ifrs-full": ["ProfitLoss"]},
            "duration": True,
        },
        "assets": {
            "label": "Активы",
            "tags": {"us-gaap": ["Assets"], "ifrs-full": ["Assets"]},
            "duration": False,
        },
        "liabilities": {
            "label": "Обязательства",
            "tags": {"us-gaap": ["Liabilities"], "ifrs-full": ["Liabilities"]},
            "duration": False,
        },
        "cash": {
            "label": "Денежные средства",
            "tags": {
                "us-gaap": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
                "ifrs-full": ["CashAndCashEquivalents"],
            },
            "duration": False,
        },
        "current_assets": {
            "label": "Оборотные активы",
            "tags": {"us-gaap": ["AssetsCurrent"], "ifrs-full": ["CurrentAssets"]},
            "duration": False,
        },
        "current_liabilities": {
            "label": "Краткосрочные обязательства",
            "tags": {"us-gaap": ["LiabilitiesCurrent"], "ifrs-full": ["CurrentLiabilities"]},
            "duration": False,
        },
        "operating_cash_flow": {
            "label": "Операционный денежный поток",
            "tags": {
                "us-gaap": ["NetCashProvidedByUsedInOperatingActivities"],
                "ifrs-full": ["CashFlowsFromUsedInOperatingActivities"],
            },
            "duration": True,
        },
        "capital_expenditure": {
            "label": "Капитальные затраты",
            "tags": {
                "us-gaap": ["PaymentsToAcquirePropertyPlantAndEquipment"],
                "ifrs-full": ["PurchaseOfPropertyPlantAndEquipment"],
            },
            "duration": True,
        },
        "equity": {
            "label": "Собственный капитал",
            "tags": {
                "us-gaap": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
                "ifrs-full": ["Equity"],
            },
            "duration": False,
        },
    }
    try:
        response = requests.get(
            "https://data.sec.gov/api/xbrl/companyfacts/CIK" + cik + ".json",
            headers={"User-Agent": _SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"},
            timeout=(5, 35),
        )
        response.raise_for_status()
        payload = response.json()
        facts = payload.get("facts") if isinstance(payload, dict) else {}
        series = {}
        selected_tags = {}
        for metric, spec in metric_specs.items():
            selected = None
            observations = []
            for taxonomy in ("us-gaap", "ifrs-full"):
                concepts = (facts.get(taxonomy) or {}) if isinstance(facts, dict) else {}
                for tag_name in spec["tags"].get(taxonomy, []):
                    units = (concepts.get(tag_name) or {}).get("units") or {}
                    candidate = units.get("USD") or []
                    if candidate:
                        selected = (taxonomy, tag_name)
                        observations = candidate
                        break
                if selected:
                    break
            selected_tags[metric] = (selected[0] + ":" + selected[1]) if selected else None
            if not selected:
                series[metric] = {}
                continue
            best = {}
            for fact in observations:
                if not isinstance(fact, dict) or fact.get("form") not in annual_forms:
                    continue
                end_date = str(fact.get("end") or "")
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", end_date):
                    continue
                start_date = str(fact.get("start") or "")
                if spec["duration"]:
                    if not start_date:
                        continue
                    try:
                        duration_days = (datetime.strptime(end_date, "%Y-%m-%d") - datetime.strptime(start_date, "%Y-%m-%d")).days
                    except ValueError:
                        continue
                    if not 330 <= duration_days <= 400:
                        continue
                elif start_date:
                    continue
                year = end_date[:4]
                filed = str(fact.get("filed") or "")
                key = (year, start_date, end_date)
                current = best.get(key)
                if current is None or filed > str(current.get("filed") or ""):
                    best[key] = fact
            by_year = {}
            for fact in best.values():
                year = str(fact.get("end") or "")[:4]
                current = by_year.get(year)
                if current is None or str(fact.get("filed") or "") > str(current.get("filed") or ""):
                    by_year[year] = fact
            series[metric] = {
                year: {
                    "value": fact.get("val"),
                    "end": fact.get("end"),
                    "start": fact.get("start"),
                    "filed": fact.get("filed"),
                    "form": fact.get("form"),
                    "accession": fact.get("accn"),
                }
                for year, fact in sorted(by_year.items(), key=lambda item: item[0], reverse=True)[:6]
            }
        years = sorted({year for values in series.values() for year in values}, reverse=True)
        return jsonify({
            "success": True,
            "cik": cik,
            "company": str(payload.get("entityName") or "")[:250],
            "years": years,
            "metrics": {key: {"label": metric_specs[key]["label"], "tag": selected_tags[key], "values": series[key]} for key in metric_specs},
            "source": "SEC EDGAR Company Facts / us-gaap + ifrs-full",
            "source_url": "https://data.sec.gov/api/xbrl/companyfacts/CIK" + cik + ".json",
            "filing_base_url": "https://www.sec.gov/Archives/edgar/data/" + str(int(cik)) + "/",
            "note": "Показаны только стандартные us-gaap/ifrs-full факты в USD из годовых 10-K/20-F/40-F. Отсутствие значения означает, что показатель не найден в выбранных тегах; это не ноль. Сверяй цифры с исходной отчётностью и учитывай изменения учётной политики.",
        })
    except requests.RequestException as exc:
        app.logger.warning("SEC company facts lookup failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Финансовые факты SEC EDGAR временно недоступны."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("SEC company facts response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать финансовые факты SEC."}), 502


@app.route("/api/corporate-intelligence/news-search", methods=["GET"])
def api_corporate_intelligence_news_search():
    """Search recent public news coverage via GDELT DOC 2.0."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 2 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи название длиной от 2 до 120 символов."}), 400
    try:
        response = requests.get(
            "https://api.gdeltproject.org/api/v2/doc/doc",
            params={"query": '"' + query + '"', "mode": "ArtList", "format": "json",
                    "maxrecords": 25, "timespan": "3months", "sort": "HybridRel"},
            headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"},
            timeout=(5, 25),
        )
        response.raise_for_status()
        if "json" not in str(response.headers.get("Content-Type") or "").lower():
            app.logger.warning("GDELT returned non-JSON response for corporate news search")
            return jsonify({"success": False, "error": "Публичный поисковый сервис вернул некорректный ответ."}), 502
        payload = response.json()
        articles = payload.get("articles") if isinstance(payload, dict) else []
        results = []
        for article in articles if isinstance(articles, list) else []:
            if not isinstance(article, dict):
                continue
            url = str(article.get("url") or "").strip()
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                continue
            results.append({
                "title": str(article.get("title") or "Без заголовка")[:500],
                "url": url[:2048],
                "domain": str(article.get("domain") or parsed.netloc)[:180],
                "published_at": str(article.get("seendate") or "")[:40],
                "language": str(article.get("language") or "")[:40],
                "source_country": str(article.get("sourcecountry") or "")[:80],
                "source": "GDELT DOC 2.0",
            })
        return jsonify({"success": True, "query": query, "source": "GDELT DOC 2.0",
                        "timespan": "3months", "count": len(results), "results": results,
                        "note": "Поиск по публикациям СМИ за последние три месяца. Упоминание компании не доказывает достоверность материала или деловую связь."})
    except requests.RequestException as exc:
        app.logger.warning("Corporate GDELT news search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Поиск публикаций GDELT временно недоступен."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("Corporate GDELT response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать публикации GDELT."}), 502



@app.route("/api/corporate-intelligence/relationship-leads", methods=["GET"])
def api_corporate_intelligence_relationship_leads():
    """Find public-press leads for supplier, customer, or partner relationship research."""
    company = str(request.args.get("company") or "").strip()
    kind = str(request.args.get("kind") or "partner").strip().lower()
    if len(company) < 2 or len(company) > 120:
        return jsonify({"success": False, "error": "Название компании должно содержать от 2 до 120 символов."}), 400
    searches = {
        "supplier": ("Поставщик / снабжение", 'supplier OR suppliers OR vendor OR vendors OR "supply agreement" OR "selected as supplier"'),
        "customer": ("Клиент / заказчик", 'customer OR customers OR client OR clients OR "customer story" OR "case study"'),
        "partner": ("Партнёрство / альянс", 'partner OR partners OR partnership OR alliance OR "strategic collaboration"'),
        "product_brand": ("Продукты / бренды", 'product OR products OR brand OR brands OR portfolio OR trademark'),
        "project": ("Проекты / внедрения", 'project OR projects OR deployment OR installation OR implementation OR "case study"'),
        "location": ("Филиалы / география", 'branch OR branches OR office OR offices OR locations OR headquarters OR facility'),
        "ownership": ("Владение / корпоративная структура", 'subsidiary OR subsidiaries OR parent company OR shareholder OR ownership OR acquisition'),
        "reputation": ("Публичные заявления / репутация", '"press release" OR announcement OR statement OR award OR certification OR recall OR investigation'),
        "certifications": ("Сертификаты / лицензии / авторизации", 'certification OR certified OR licence OR license OR accreditation OR ISO OR CE marking OR authorized service'),
        "procurement": ("Государственные закупки / контракты", 'public tender OR public procurement OR contract award OR framework agreement OR government contract'),
        "risk_compliance": ("Регуляторные / судебные / риск-упоминания", 'sanction OR sanctions OR enforcement OR lawsuit OR litigation OR insolvency OR bankruptcy OR regulator OR recall'),
        "digital_presence": ("Цифровое присутствие", 'official website OR domain OR social media OR LinkedIn OR contact page OR digital presence'),
        "management": ("Публично заявленное руководство", 'board of directors OR executive team OR management team OR chief executive OR managing director OR company director'),
    }
    if kind not in searches:
        return jsonify({"success": False, "error": "Недопустимая категория исследования."}), 400
    label, terms = searches[kind]
    expression = '"' + company.replace('"', ' ') + '" (' + terms + ')'
    try:
        response = requests.get(
            "https://api.gdeltproject.org/api/v2/doc/doc",
            params={"query": expression, "mode": "ArtList", "format": "json",
                    "maxrecords": 30, "timespan": "1year", "sort": "HybridRel"},
            headers={"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0"},
            timeout=(5, 30),
        )
        response.raise_for_status()
        if "json" not in str(response.headers.get("Content-Type") or "").lower():
            app.logger.warning("GDELT returned non-JSON relationship lead response")
            return jsonify({"success": False, "error": "Публичный поисковый сервис вернул некорректный ответ."}), 502
        payload = response.json()
        articles = payload.get("articles") if isinstance(payload, dict) else []
        results, seen = [], set()
        for article in articles if isinstance(articles, list) else []:
            if not isinstance(article, dict):
                continue
            url = str(article.get("url") or "").strip()
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc or url in seen:
                continue
            seen.add(url)
            results.append({
                "title": str(article.get("title") or "Без заголовка")[:500],
                "url": url[:2048],
                "domain": str(article.get("domain") or parsed.netloc)[:180],
                "published_at": str(article.get("seendate") or "")[:40],
                "language": str(article.get("language") or "")[:40],
                "source_country": str(article.get("sourcecountry") or "")[:80],
                "source": "GDELT DOC 2.0",
                "lead_type": kind,
                "lead_label": label,
                "status": "candidate",
            })
        # Supplement GDELT press coverage with general web search. GDELT is
        # news-centric and misses manufacturer dealer/partner directories,
        # distributor locator pages, catalogues and official announcements.
        # Search hits are always leads: no search snippet is promoted to a
        # verified relationship without inspecting the actual primary page.
        web_queries = [
            '"' + company.replace('"', ' ') + '" (partner OR partners OR partnership OR alliance OR distributor OR dealer OR representative)',
            '"' + company.replace('"', ' ') + '" (authorized OR authorised OR official distributor OR reseller OR sales representative)',
            '"' + company.replace('"', ' ') + '" (партнёр OR партнер OR дистрибьютор OR представитель OR дилер OR авторизованный)',
            '"' + company.replace('"', ' ') + '" (partner OR Vertriebspartner OR Händler OR Vertreter OR distribuidor OR revendeur)',
        ]
        web_seen = set()
        web_errors = []
        for web_query in web_queries:
            try:
                web_response = requests.get(
                    "https://html.duckduckgo.com/html/",
                    params={"q": web_query},
                    headers={"User-Agent": "Mozilla/5.0 (compatible; OSINT-Panel-Corporate-Intelligence/1.0)",
                             "Accept": "text/html"},
                    timeout=(5, 15),
                )
                web_response.raise_for_status()
                web_soup = BeautifulSoup(web_response.text, "html.parser")
                for hit in web_soup.select(".result")[:12]:
                    anchor = hit.select_one("a.result__a")
                    if not anchor:
                        continue
                    raw_url = str(anchor.get("href") or "").strip()
                    if "uddg=" in raw_url:
                        raw_url = requests.utils.unquote(raw_url.split("uddg=", 1)[1].split("&", 1)[0])
                    parsed_hit = urlparse(raw_url)
                    if parsed_hit.scheme not in {"http", "https"} or not parsed_hit.netloc:
                        continue
                    canonical = parsed_hit._replace(fragment="").geturl()
                    if canonical in web_seen:
                        continue
                    web_seen.add(canonical)
                    snippet_node = hit.select_one(".result__snippet")
                    results.append({
                        "title": str(anchor.get_text(" ", strip=True) or parsed_hit.netloc)[:500],
                        "url": canonical[:2048],
                        "domain": str(parsed_hit.netloc)[:180],
                        "excerpt": str(snippet_node.get_text(" ", strip=True) if snippet_node else "")[:700],
                        "source": "DuckDuckGo — общий веб-поиск",
                        "search_query": web_query[:500],
                        "lead_type": kind,
                        "lead_label": label,
                        "status": "candidate",
                        "evidence_class": "search_result_not_verified",
                    })
            except requests.RequestException as web_exc:
                web_errors.append(type(web_exc).__name__)
        return jsonify({
            "success": True, "company": company, "kind": kind, "kind_label": label,
            "source": "GDELT DOC 2.0 + DuckDuckGo web search",
            "timespan": "1year for GDELT; general web index for DuckDuckGo",
            "search_expression": expression,
            "web_search_queries": web_queries,
            "count": len(results), "results": results,
            "web_search_errors": web_errors,
            "note": "Результаты общего веб-поиска расширяют охват за пределы СМИ и могут включать сайты производителей, каталоги дилеров и официальные объявления. Все совпадения остаются кандидатами: поисковый сниппет не является доказательством. Подтверждение возможно только после проверки страницы первоисточника, точного юридического лица, роли и территории."
        })
    except requests.RequestException as exc:
        app.logger.warning("Corporate relationship lead search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Поиск кандидатов временно недоступен."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("Corporate relationship lead response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать результаты поиска."}), 502


@app.route("/api/corporate-intelligence/official-site-leads", methods=["GET"])
def api_corporate_intelligence_official_site_leads():
    """Inspect a company's public website sitemap and selected public pages for relationship evidence leads."""
    company = str(request.args.get("company") or "").strip()[:120]
    domain_raw = str(request.args.get("domain") or "").strip()
    kind = str(request.args.get("kind") or "partner").strip().lower()
    terms = {
        "supplier": ["supplier", "suppliers", "vendor", "vendors", "supply chain", "procurement", "поставщик", "поставщики", "закупк"],
        "customer": ["customer", "customers", "client", "clients", "case study", "customer story", "клиент", "заказчик"],
        "partner": ["partner", "partners", "partnership", "alliance", "ecosystem", "партнёр", "партнер", "сотруднич"],
        "product_brand": ["product", "products", "brand", "brands", "portfolio", "trademark", "продукт", "бренд", "ассортимент"],
        "project": ["project", "projects", "deployment", "installation", "implementation", "case study", "проект", "внедрение", "реализация"],
        "location": ["branch", "branches", "office", "offices", "locations", "headquarters", "филиал", "офис", "представительство", "адрес"],
        "ownership": ["subsidiary", "subsidiaries", "parent company", "shareholder", "ownership", "дочерняя компания", "акционер", "владелец", "учредитель"],
        "reputation": ["press release", "announcement", "statement", "award", "certification", "recall", "news", "пресс-релиз", "заявление", "награда", "сертификат"],
        "certifications": ["certification", "certified", "license", "licence", "accreditation", "ISO", "CE", "сертификат", "лицензия", "аккредитация", "авторизация"],
        "procurement": ["tender", "tenders", "public procurement", "contract award", "framework agreement", "government contract", "тендер", "госзакупка", "контракт"],
        "risk_compliance": ["sanction", "sanctions", "enforcement", "lawsuit", "litigation", "insolvency", "bankruptcy", "regulator", "recall", "судебный", "банкротство", "санкции", "регулятор"],
        "digital_presence": ["official website", "domain", "social media", "LinkedIn", "contact", "website", "социальные сети", "контакты", "сайт"],
        "management": ["board of directors", "executive team", "management team", "chief executive", "managing director", "company director", "руководство", "директор", "правление", "менеджмент"],
    }
    if len(company) < 2 or not domain_raw or len(domain_raw) > 253:
        return jsonify({"success": False, "error": "Укажи название компании и её официальный домен."}), 400
    if kind not in terms:
        return jsonify({"success": False, "error": "Недопустимая категория исследования."}), 400
    if "://" in domain_raw or "/" in domain_raw or "@" in domain_raw:
        return jsonify({"success": False, "error": "Укажи только домен, без протокола и пути."}), 400
    parsed = urlparse("https://" + domain_raw)
    host = (parsed.hostname or "").rstrip(".").lower()
    if not host or parsed.port not in (None, 443) or not _is_public_host(host):
        return jsonify({"success": False, "error": "Домен некорректен, не разрешается или ведёт на непубличный адрес."}), 400
    allowed_hosts = {host}
    session = requests.Session()
    session.headers.update({"User-Agent": "OSINT-Panel-Corporate-Intelligence/1.0 (+public-site-research)", "Accept": "text/html,application/xml,text/xml;q=0.9,*/*;q=0.5"})
    fetched = {}
    blocked = []
    def fetch_public(url, max_bytes=1800000):
        current = url
        for _ in range(4):
            p = urlparse(current)
            h = (p.hostname or "").rstrip(".").lower()
            if p.scheme not in {"http", "https"} or h not in allowed_hosts or p.username or p.password or p.port not in (None, 80, 443) or not _is_public_host(h):
                blocked.append(current[:300])
                return None
            try:
                response = session.get(current, timeout=(5, 12), allow_redirects=False, stream=True)
                if response.status_code in {301, 302, 303, 307, 308}:
                    location = response.headers.get("Location")
                    response.close()
                    if not location:
                        return None
                    current = urljoin(current, location)
                    continue
                if response.status_code >= 400:
                    response.close()
                    return None
                content_type = str(response.headers.get("Content-Type") or "").lower()
                if not any(t in content_type for t in ("text/html", "xml", "text/plain", "application/xhtml")):
                    response.close()
                    return None
                chunks, total = [], 0
                for chunk in response.iter_content(65536):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        response.close()
                        return None
                    chunks.append(chunk)
                response.close()
                return b"".join(chunks), current, content_type
            except requests.RequestException:
                return None
        return None
    try:
        base = "https://" + host
        sitemap_urls = [base + "/sitemap.xml"]
        robots = fetch_public(base + "/robots.txt", 250000)
        if robots:
            for line in robots[0].decode("utf-8", "ignore").splitlines():
                if line.lower().startswith("sitemap:"):
                    candidate = line.split(":", 1)[1].strip()
                    cp = urlparse(candidate)
                    if cp.scheme in {"http", "https"} and (cp.hostname or "").rstrip(".").lower() == host:
                        sitemap_urls.append(candidate)
        page_candidates = []
        seen_sitemaps = set()
        for sitemap_url in sitemap_urls[:4]:
            if sitemap_url in seen_sitemaps:
                continue
            seen_sitemaps.add(sitemap_url)
            result = fetch_public(sitemap_url, 1500000)
            if not result:
                continue
            soup = BeautifulSoup(result[0], "html.parser")
            for loc in soup.find_all("loc")[:150]:
                candidate = (loc.get_text(" ", strip=True) or "").strip()
                cp = urlparse(candidate)
                if cp.scheme in {"http", "https"} and (cp.hostname or "").rstrip(".").lower() == host:
                    if candidate.lower().endswith(".xml") and "sitemap" in candidate.lower() and len(seen_sitemaps) < 8:
                        seen_sitemaps.add(candidate)
                        nested = fetch_public(candidate, 1500000)
                        if nested:
                            nested_soup = BeautifulSoup(nested[0], "html.parser")
                            for nested_loc in nested_soup.find_all("loc")[:150]:
                                nested_url = nested_loc.get_text(" ", strip=True)
                                np = urlparse(nested_url)
                                if np.scheme in {"http", "https"} and (np.hostname or "").rstrip(".").lower() == host:
                                    page_candidates.append(nested_url)
                    else:
                        page_candidates.append(candidate)
        if not page_candidates:
            home = fetch_public(base, 1000000)
            if home:
                home_soup = BeautifulSoup(home[0], "html.parser")
                for link in home_soup.find_all("a", href=True):
                    candidate = urljoin(base, str(link.get("href") or ""))
                    cp = urlparse(candidate)
                    if cp.scheme in {"http", "https"} and (cp.hostname or "").rstrip(".").lower() == host:
                        page_candidates.append(candidate)
        unique = list(dict.fromkeys(page_candidates))
        selected = sorted(unique, key=lambda u: (0 if any(t in u.lower() for t in terms[kind]) else 1, len(u)))[:40]
        results, visited = [], set()
        for page_url in selected:
            if page_url in visited or len(results) >= 20:
                continue
            visited.add(page_url)
            page = fetch_public(page_url, 1200000)
            if not page:
                continue
            soup = BeautifulSoup(page[0], "html.parser")
            for node in soup(["script", "style", "noscript", "svg"]):
                node.decompose()
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            text_content = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
            lowered = text_content.casefold()
            matched = [term for term in terms[kind] if term.casefold() in lowered]
            if not matched:
                continue
            term = matched[0]
            pos = lowered.find(term.casefold())
            excerpt = text_content[max(0, pos - 220):min(len(text_content), pos + 420)]
            results.append({
                "company": company, "domain": host, "title": title[:300] or page_url,
                "url": page[1][:2048], "matched_terms": matched[:8],
                "excerpt": excerpt[:700], "kind": kind, "status": "candidate",
                "source": "Официальный публичный сайт (страницы/sitemap)",
            })
        return jsonify({
            "success": True, "company": company, "domain": host, "kind": kind,
            "pages_checked": len(visited), "count": len(results), "results": results,
            "source": "Официальный публичный сайт",
            "note": "Найдены только текстовые совпадения на публичных страницах сайта. Это поисковые зацепки, а не доказательство коммерческой связи. Проверь контекст, дату, стороны и документы. Обход ограничен указанным доменом; внешние перенаправления блокируются."
        })
    except Exception as exc:
        app.logger.warning("Official-site relationship research failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать публичный сайт компании."}), 502
    finally:
        session.close()


_SEC_TICKER_CACHE = {"expires_at": 0.0, "records": []}
_SEC_TICKER_CACHE_LOCK = threading.Lock()
_SEC_USER_AGENT = "OSINT-Panel/4.2 (contact: ERRORoX@users.noreply.github.com)"


@app.route("/api/corporate-intelligence/sec-search", methods=["GET"])
def api_corporate_intelligence_sec_search():
    """Search SEC EDGAR company/ticker/CIK associations for US filers."""
    query = str(request.args.get("q") or "").strip()
    if len(query) < 1 or len(query) > 120:
        return jsonify({"success": False, "error": "Введи запрос длиной от 1 до 120 символов."}), 400
    now = datetime.now(timezone.utc).timestamp()
    try:
        with _SEC_TICKER_CACHE_LOCK:
            if now >= float(_SEC_TICKER_CACHE.get("expires_at") or 0):
                response = requests.get(
                    "https://www.sec.gov/files/company_tickers.json",
                    headers={"User-Agent": _SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"},
                    timeout=(5, 25),
                )
                response.raise_for_status()
                payload = response.json()
                records = list(payload.values()) if isinstance(payload, dict) else []
                _SEC_TICKER_CACHE["records"] = [x for x in records if isinstance(x, dict)]
                _SEC_TICKER_CACHE["expires_at"] = now + 21600
            records = list(_SEC_TICKER_CACHE.get("records") or [])
        q = query.casefold()
        results = []
        for item in records:
            name = str(item.get("title") or "")
            ticker = str(item.get("ticker") or "")
            if q not in name.casefold() and q != ticker.casefold():
                continue
            try:
                cik = str(int(item.get("cik_str"))).zfill(10)
            except (TypeError, ValueError):
                continue
            results.append({
                "cik": cik, "ticker": ticker, "name": name[:250],
                "sec_url": "https://www.sec.gov/edgar/browse/?CIK=" + cik,
                "source": "U.S. SEC EDGAR company_tickers.json",
            })
            if len(results) >= 20:
                break
        return jsonify({"success": True, "query": query, "source": "SEC EDGAR",
                        "count": len(results), "results": results,
                        "note": "Справочник SEC охватывает организации, представленные в EDGAR; отсутствие результата не означает отсутствие регистрации в другой стране."})
    except requests.RequestException as exc:
        app.logger.warning("SEC company search failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Справочник SEC EDGAR временно недоступен."}), 502
    except (ValueError, TypeError) as exc:
        app.logger.warning("SEC company ticker response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать справочник SEC."}), 502


@app.route("/api/corporate-intelligence/sec-filings", methods=["GET"])
def api_corporate_intelligence_sec_filings():
    """Retrieve recent public SEC EDGAR filing metadata for a CIK."""
    cik_raw = str(request.args.get("cik") or "").strip()
    if not re.fullmatch(r"[0-9]{1,10}", cik_raw):
        return jsonify({"success": False, "error": "Укажи CIK из 1–10 цифр."}), 400
    cik = cik_raw.zfill(10)
    try:
        response = requests.get(
            "https://data.sec.gov/submissions/CIK" + cik + ".json",
            headers={"User-Agent": _SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"},
            timeout=(5, 25),
        )
        response.raise_for_status()
        payload = response.json()
        recent = ((payload.get("filings") or {}).get("recent") or {}) if isinstance(payload, dict) else {}
        forms = recent.get("form") or []
        dates = recent.get("filingDate") or []
        accessions = recent.get("accessionNumber") or []
        documents = recent.get("primaryDocument") or []
        count = min(len(forms), len(dates), len(accessions), len(documents), 30)
        filings = []
        for index in range(count):
            accession = str(accessions[index] or "")
            document = str(documents[index] or "")
            if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
                continue
            accession_path = accession.replace("-", "")
            filing_url = ""
            if document and not document.startswith("/") and ".." not in document:
                filing_url = "https://www.sec.gov/Archives/edgar/data/" + str(int(cik)) + "/" + accession_path + "/" + quote(document)
            filings.append({
                "form": str(forms[index] or ""),
                "filing_date": str(dates[index] or ""),
                "accession": accession,
                "document": document[:250],
                "url": filing_url or ("https://www.sec.gov/edgar/browse/?CIK=" + cik),
            })
        return jsonify({
            "success": True, "cik": cik,
            "company": str(payload.get("name") or "")[:250],
            "tickers": payload.get("tickers") or [],
            "exchanges": payload.get("exchanges") or [],
            "sic": str(payload.get("sic") or ""),
            "sic_description": str(payload.get("sicDescription") or "")[:250],
            "fiscal_year_end": str(payload.get("fiscalYearEnd") or ""),
            "filings": filings,
            "source": "SEC EDGAR submissions API",
        })
    except requests.RequestException as exc:
        app.logger.warning("SEC submissions lookup failed: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "История раскрытий SEC временно недоступна."}), 502
    except (ValueError, TypeError, KeyError) as exc:
        app.logger.warning("SEC submissions response invalid: %s", type(exc).__name__)
        return jsonify({"success": False, "error": "Не удалось обработать историю раскрытий SEC."}), 502



@app.route("/api/corporate-intelligence/research-runs/<run_id>/graph", methods=["POST"])
def api_corporate_research_run_graph(run_id):
    """Import only independently verified corporate relationships into the shared graph."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", str(run_id or "")):
        return jsonify({"success": False, "error": "Некорректный идентификатор исследования."}), 400
    report = get_research_run(run_id)
    if not report:
        return jsonify({"success": False, "error": "Исследование не найдено в SQLite."}), 404
    company = str(report.get("company") or report.get("query") or "Неизвестная компания").strip()
    verified = get_verified_findings_for_run(run_id)
    if not verified:
        return jsonify({
            "success": True, "run_id": run_id, "added_nodes": 0, "submitted_edges": 0,
            "skipped_records": 0, "confirmed_relationships": 0,
            "message": "Подтверждённых связей с приложенным первоисточником пока нет. Кандидаты остаются в досье и в общий граф не добавлены."
        })
    base_company = re.sub(r"^(?:MB|UAB|AB|AS|SIA|OÜ|OU|SA|BV|NV|GmbH|Ltd\\.?|Limited|Inc\\.?|LLC|PLC)\\s+", "", company, flags=re.IGNORECASE).strip() or company
    company_id = hashlib.sha256(re.sub(r"\\s+", " ", base_company).casefold().encode("utf-8")).hexdigest()[:24]
    root_id = "ci-research-company-" + company_id
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    nodes = [{
        "id": root_id, "type": "organization", "label": company[:180],
        "details": "Компания из сохранённого исследования Corporate Intelligence.",
        "provenance": {"source": "Corporate Intelligence / SQLite", "tool_id": "corporate-intelligence",
                       "observed_at": now, "evidence": "Центральная компания исследования; юридическая идентичность хранится отдельно.",
                       "confidence": 0.8}
    }]
    edges = []
    graph_entity_types = {"organization", "supplier", "customer", "partner", "ownership"}
    for finding in verified[:899]:
        finding_id = str(finding.get("id") or "")
        label = str(finding.get("name") or "").strip()
        entity_type = str(finding.get("entity_type") or "organization").strip().lower()
        if not finding_id or not label or entity_type not in graph_entity_types:
            continue
        evidence = finding.get("evidence") if isinstance(finding.get("evidence"), list) else []
        if not evidence:
            continue
        best = evidence[0]
        source_url = str(best.get("source_url") or "").strip()
        excerpt = str(best.get("evidence_text") or "").strip()
        source_name = str(best.get("source_name") or "Официальный первоисточник")
        if not source_url.startswith(("http://", "https://")) or not excerpt:
            continue
        node_id = "ci-verified-finding-" + finding_id
        role = str(finding.get("role") or "Подтверждённая деловая связь").strip()
        status = str(finding.get("verification_status") or "").lower()
        confidence = 0.98 if status in {"manufacturer_verified", "manufacturer_listed"} else 0.95
        evidence_summary = " | ".join(
            str(item.get("source_name") or "Источник") + ": " + str(item.get("evidence_text") or "")[:450]
            for item in evidence[:4]
        )
        nodes.append({
            "id": node_id, "type": "organization", "label": label[:180],
            "details": ("Статус: " + status + " | Роль: " + role + " | Подтверждающие источники: " +
                        ", ".join(str(item.get("source_name") or "Источник") for item in evidence[:4]))[:1400],
            "provenance": {"source": source_name, "tool_id": "corporate-intelligence",
                           "observed_at": now, "source_url": source_url,
                           "evidence": evidence_summary[:1200], "confidence": confidence}
        })
        edges.append({
            "source": root_id, "target": node_id, "label": role[:100],
            "directed": False,
            "provenance": {"source": source_name, "tool_id": "corporate-intelligence",
                           "observed_at": now, "source_url": source_url,
                           "evidence": excerpt[:1200], "confidence": confidence}
        })
    if not edges:
        return jsonify({"success": True, "run_id": run_id, "added_nodes": 0, "submitted_edges": 0,
                        "confirmed_relationships": 0,
                        "message": "Нет подтверждённых записей с пригодным первоисточником. Ничего не добавлено в граф."})
    try:
        graph = merge_graph_data({"nodes": nodes, "edges": edges})
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({
        "success": True, "run_id": run_id, "added_nodes": len(nodes) - 1,
        "submitted_edges": len(edges), "confirmed_relationships": len(edges),
        "skipped_records": max(0, len(verified) - len(edges)), "graph": graph,
        "message": "В общий граф переданы только подтверждённые связи с первоисточниками. Неподтверждённые кандидаты не импортировались."
    })


@app.route("/api/corporate-intelligence/graph", methods=["POST"])
def api_corporate_intelligence_graph():
    """Merge saved company profiles and sourced business links into the active OSINT graph."""
    state = get_corporate_state()
    companies = state.get("companies") if isinstance(state.get("companies"), list) else []
    relations = state.get("relations") if isinstance(state.get("relations"), list) else []
    if not companies:
        return jsonify({"success": False, "error": "В портфеле пока нет компаний."}), 400

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    nodes = []
    edges = []
    company_node_ids = {}
    for company in companies:
        if not isinstance(company, dict):
            continue
        company_id = str(company.get("id") or "")
        name = str(company.get("name") or "").strip()
        if not company_id or not name:
            continue
        node_id = "ci-org-" + re.sub(r"[^a-zA-Z0-9_-]", "", company_id)[:64]
        company_node_ids[company_id] = node_id
        domain = str(company.get("domain") or "").strip().lower()
        details = " | ".join(
            item for item in (
                "Страна: " + str(company.get("country")) if company.get("country") else "",
                "Отрасль: " + str(company.get("sector")) if company.get("sector") else "",
                "Домен: " + domain if domain else "",
                "Заметки: " + str(company.get("notes"))[:500] if company.get("notes") else "",
            ) if item
        )
        nodes.append({
            "id": node_id, "type": "organization", "label": name[:180],
            "details": details[:1200],
            "provenance": {
                "source": "Corporate Intelligence profile",
                "tool_id": "corporate-intelligence",
                "observed_at": now,
                "evidence": "Профиль компании создан аналитиком; поля требуют независимой проверки.",
                "confidence": 0.5,
            },
        })
        if domain:
            domain_id = "ci-domain-" + re.sub(r"[^a-zA-Z0-9_-]", "", company_id)[:64]
            nodes.append({
                "id": domain_id, "type": "domain", "label": domain[:180],
                "details": "Указан как официальный домен в профиле компании " + name[:150],
                "provenance": {
                    "source": "Corporate Intelligence profile",
                    "tool_id": "corporate-intelligence",
                    "observed_at": now,
                    "evidence": "Домен указан аналитиком; владение компанией не подтверждено.",
                    "confidence": 0.5,
                },
            })
            edges.append({
                "source": node_id, "target": domain_id, "label": "Указанный официальный домен",
                "directed": True,
                "provenance": {
                    "source": "Corporate Intelligence profile",
                    "tool_id": "corporate-intelligence",
                    "observed_at": now,
                    "evidence": "Связь внесена вручную и требует проверки.",
                    "confidence": 0.5,
                },
            })

    for relation in relations:
        if not isinstance(relation, dict):
            continue
        source_id = company_node_ids.get(str(relation.get("a") or ""))
        target_id = company_node_ids.get(str(relation.get("b") or ""))
        if not source_id or not target_id or source_id == target_id:
            continue
        source_url = str(relation.get("url") or "").strip()
        parsed = urlparse(source_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            continue
        evidence = str(relation.get("evidence") or "").strip()[:1000]
        relation_type = str(relation.get("type") or "Публичная деловая связь").strip()[:80]
        edges.append({
            "source": source_id, "target": target_id,
            "label": relation_type + " (требует проверки)",
            "directed": True,
            "provenance": {
                "source": "Public source supplied by analyst",
                "tool_id": "corporate-intelligence",
                "observed_at": now,
                "source_url": source_url,
                "evidence": evidence,
                "confidence": 0.5,
            },
        })

    if not nodes:
        return jsonify({"success": False, "error": "Не найдено корректных профилей для графа."}), 400
    try:
        graph = merge_graph_data({"nodes": nodes, "edges": edges})
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    return jsonify({
        "success": True,
        "added_nodes": len(nodes),
        "submitted_edges": len(edges),
        "graph": graph,
        "message": "Компании и источники добавлены в активный OSINT-граф. Связи помечены как требующие проверки.",
    })


@app.route("/api/corporate-intelligence/report.pdf", methods=["GET"])
def api_corporate_intelligence_report_pdf():
    """Build a source-aware PDF report from the saved Corporate Intelligence portfolio."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
        from xml.sax.saxutils import escape
    except ImportError:
        return jsonify({"success": False, "error": "Для PDF-отчёта требуется пакет reportlab."}), 503

    state = get_corporate_state()
    companies = state.get("companies") if isinstance(state.get("companies"), list) else []
    relations = state.get("relations") if isinstance(state.get("relations"), list) else []
    buffer = io.BytesIO()

    font_name = "Helvetica"
    font_bold = "Helvetica-Bold"
    font_candidates = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
    )
    for regular_path, bold_path in font_candidates:
        if os.path.isfile(regular_path) and os.path.isfile(bold_path):
            try:
                pdfmetrics.registerFont(TTFont("CorporateUnicode", regular_path))
                pdfmetrics.registerFont(TTFont("CorporateUnicode-Bold", bold_path))
                font_name, font_bold = "CorporateUnicode", "CorporateUnicode-Bold"
                break
            except Exception:
                continue

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CI_Title", parent=styles["Title"], fontName=font_bold, fontSize=19, leading=24, textColor=colors.HexColor("#153452"), alignment=TA_LEFT, spaceAfter=8))
    styles.add(ParagraphStyle(name="CI_Heading", parent=styles["Heading2"], fontName=font_bold, fontSize=12, leading=16, textColor=colors.HexColor("#1c5278"), spaceBefore=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="CI_Body", parent=styles["BodyText"], fontName=font_name, fontSize=9, leading=13, spaceAfter=4))
    styles.add(ParagraphStyle(name="CI_Small", parent=styles["BodyText"], fontName=font_name, fontSize=7.5, leading=10, textColor=colors.HexColor("#526477"), spaceAfter=3))
    story = [
        Paragraph("Corporate Intelligence — аналитический отчёт", styles["CI_Title"]),
        Paragraph("Сформирован: " + escape(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")), styles["CI_Small"]),
        Paragraph("Методология: в отчёт включены сведения, введённые аналитиком, и результаты пассивного анализа доменов. Технические совпадения не доказывают владение или деловое партнёрство. Каждая связь требует проверки первичного источника.", styles["CI_Body"]),
        Spacer(1, 4 * mm),
        Paragraph("Сводка", styles["CI_Heading"]),
        Paragraph("Компаний: %d · Зафиксированных публичных связей: %d" % (len(companies), len(relations)), styles["CI_Body"]),
    ]

    for index, company in enumerate(companies, 1):
        if not isinstance(company, dict):
            continue
        name = escape(str(company.get("name") or "Без названия")[:160])
        details = [company.get("country"), company.get("sector"), company.get("domain")]
        details_text = " · ".join(escape(str(item)[:253]) for item in details if item)
        section = [Paragraph("%d. %s" % (index, name), styles["CI_Heading"])]
        if details_text:
            section.append(Paragraph(details_text, styles["CI_Body"]))
        if company.get("notes"):
            section.append(Paragraph("Заметки: " + escape(str(company.get("notes"))[:2000]), styles["CI_Body"]))
        analysis = company.get("analysis") if isinstance(company.get("analysis"), dict) else None
        if analysis:
            output = str(analysis.get("output") or "")[:5000]
            if output:
                section.append(Paragraph("Результат доменного анализа:", styles["CI_Small"]))
                section.append(Paragraph(escape(output).replace("\n", "<br/>"), styles["CI_Small"]))
        story.append(KeepTogether(section))

    story.append(Paragraph("Публичные деловые связи", styles["CI_Heading"]))
    if not relations:
        story.append(Paragraph("Связи не зафиксированы.", styles["CI_Body"]))
    else:
        for relation in relations:
            if not isinstance(relation, dict):
                continue
            company_a = next((x.get("name") for x in companies if isinstance(x, dict) and x.get("id") == relation.get("a")), "Компания не найдена")
            company_b = next((x.get("name") for x in companies if isinstance(x, dict) and x.get("id") == relation.get("b")), "Компания не найдена")
            story.append(Paragraph(
                escape(str(company_a)[:160]) + " → " + escape(str(company_b)[:160]) +
                " · " + escape(str(relation.get("type") or "Связь")) +
                " · статус: требует проверки",
                styles["CI_Body"],
            ))
            if relation.get("evidence"):
                story.append(Paragraph("Основание: " + escape(str(relation.get("evidence"))[:1500]), styles["CI_Small"]))
            if relation.get("url"):
                story.append(Paragraph("Источник: " + escape(str(relation.get("url"))[:2048]), styles["CI_Small"]))

    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph("Ограничения: отчёт отражает состояние локального портфеля на момент формирования. Отсутствие сведений не означает отсутствие деловых отношений. Перед передачей заказчику необходимо проверить источники, даты и юридические наименования.", styles["CI_Small"]))
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title="Corporate Intelligence Report")
    document.build(story)
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name="corporate-intelligence-report.pdf")


@app.route("/modules/spiderfoot/", methods=["GET"])
def spiderfoot_module_page():
    response = send_from_directory(_SPIDERFOOT_FRONTEND_DIR, "index.html")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/modules/spiderfoot/<path:filename>", methods=["GET"])
def spiderfoot_module_assets(filename):
    response = send_from_directory(_SPIDERFOOT_FRONTEND_DIR, filename)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/p/spiderfoot/", methods=["GET"])
def spiderfoot_legacy_page():
    return redirect("/modules/spiderfoot/", code=302)


@app.route("/api/spiderfoot/catalog", methods=["GET"])
def api_spiderfoot_catalog():
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    result = get_spiderfoot_catalog(force=request.args.get("refresh") == "1")
    return jsonify(result), (200 if result.get("success") else 503)


@app.route("/api/spiderfoot/scans", methods=["GET", "POST"])
def api_spiderfoot_scans():
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    if request.method == "GET":
        return jsonify({"success": True, "scans": list_spiderfoot_scans(request.args.get("limit", 50))})
    try:
        scan = create_spiderfoot_scan(request.get_json(silent=True) or {})
        return jsonify({"success": True, "scan": scan}), 202
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    except RuntimeError as exc:
        catalog = get_spiderfoot_catalog()
        if not catalog.get("success"):
            return jsonify(catalog), 503
        return jsonify({"success": False, "error": str(exc)}), 503


@app.route("/api/spiderfoot/scans/<scan_id>", methods=["GET"])
def api_spiderfoot_scan_detail(scan_id):
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    try:
        scan = get_spiderfoot_scan(
            scan_id,
            offset=request.args.get("offset", 0),
            limit=request.args.get("limit", 250),
        )
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
    if not scan:
        return jsonify({"success": False, "error": "Сканирование не найдено."}), 404
    return jsonify({"success": True, "scan": scan})


@app.route("/api/spiderfoot/scans/<scan_id>/graph-import", methods=["POST"])
def api_spiderfoot_scan_graph_import(scan_id):
    """Import a completed SpiderFoot scan into the active relationship graph."""
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    try:
        first = get_spiderfoot_scan(scan_id, offset=0, limit=500)
        if not first:
            return jsonify({"success": False, "error": "Сканирование не найдено."}), 404
        if first.get("status") != "completed":
            return jsonify({"success": False, "error": "В граф можно импортировать только успешно завершённое сканирование."}), 409

        events = list(first.get("events") or [])
        total = int(first.get("event_count") or len(events))
        offset = len(events)
        while offset < total:
            page = get_spiderfoot_scan(scan_id, offset=offset, limit=500)
            if not page:
                break
            batch = page.get("events") or []
            if not batch:
                break
            events.extend(batch)
            offset += len(batch)

        payload = build_spiderfoot_graph_payload(
            target=first.get("target", ""),
            events=events,
            scan_id=scan_id,
            observed_at=first.get("finished_at") or first.get("created_at") or "",
        )
        if not payload["nodes"]:
            return jsonify({
                "success": True, "imported": False, "nodes_added": 0, "edges_added": 0,
                "message": "В результатах нет поддерживаемых типов сущностей для графа.",
            })

        before = get_graph_data()
        saved = merge_graph_data(payload)
        nodes_added = max(0, len(saved.get("nodes", [])) - len(before.get("nodes", [])))
        edges_added = max(0, len(saved.get("edges", [])) - len(before.get("edges", [])))
        return jsonify({
            "success": True, "imported": True,
            "nodes_processed": len(payload["nodes"]), "edges_processed": len(payload["edges"]),
            "nodes_added": nodes_added, "edges_added": edges_added,
            "nodes_merged": max(0, len(payload["nodes"]) - nodes_added),
            "edges_merged": max(0, len(payload["edges"]) - edges_added),
            "investigation_id": saved.get("investigation_id"),
            "message": "Результаты SpiderFoot добавлены в активное расследование.",
        })
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400


@app.route("/api/spiderfoot/scans/<scan_id>/stop", methods=["POST"])
def api_spiderfoot_scan_stop(scan_id):
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    try:
        return jsonify(stop_spiderfoot_scan(scan_id))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 404


@app.route("/api/spiderfoot/scans/<scan_id>/export", methods=["GET"])
def api_spiderfoot_scan_export(scan_id):
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "SpiderFoot доступен только с локального компьютера."}), 403
    try:
        content, mimetype, filename = export_spiderfoot_scan(scan_id, request.args.get("format", "json").lower())
        return Response(
            content,
            mimetype=mimetype,
            headers={"Content-Disposition": 'attachment; filename="' + filename + '"'},
        )
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400



@app.route("/api/url-redirect-inspector", methods=["POST"])
def api_url_redirect_inspector():
    """Inspect public redirects, hostname lookalikes, and optional VirusTotal reputation."""
    if not _spiderfoot_local_request():
        return jsonify({"success": False, "error": "Инструмент доступен только с локального компьютера."}), 403
    payload = request.get_json(silent=True) or {}
    raw_url = str(payload.get("url") or "").strip()
    if not raw_url or len(raw_url) > 2048:
        return jsonify({"success": False, "error": "Укажите URL длиной не более 2048 символов."}), 400

    def validate_public_target(candidate):
        parsed = urlparse(candidate)
        if parsed.scheme.lower() not in ("http", "https"):
            raise ValueError("Разрешены только HTTP и HTTPS ссылки.")
        if parsed.username or parsed.password or not parsed.hostname:
            raise ValueError("URL содержит недопустимые учётные данные или не содержит домен.")
        try:
            port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
        except ValueError:
            raise ValueError("Некорректный порт URL.")
        if port not in (80, 443):
            raise ValueError("Проверка разрешена только для стандартных портов 80 и 443.")
        host = parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
        try:
            literal = ipaddress.ip_address(host)
            addresses = [literal]
        except ValueError:
            try:
                records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            except OSError:
                raise ValueError("Не удалось разрешить DNS-имя домена.")
            addresses = []
            for record in records:
                try:
                    addresses.append(ipaddress.ip_address(record[4][0].split("%", 1)[0]))
                except ValueError:
                    continue
        if not addresses or any(not address.is_global for address in addresses):
            raise ValueError("Локальные, приватные и специальные IP-адреса запрещены.")
        return parsed, host

    def inspect_lookalikes(host):
        from difflib import SequenceMatcher
        import unicodedata

        known = {
            "google": "google.com", "microsoft": "microsoft.com", "apple": "apple.com",
            "paypal": "paypal.com", "amazon": "amazon.com", "facebook": "facebook.com",
            "instagram": "instagram.com", "whatsapp": "whatsapp.com", "telegram": "telegram.org",
            "github": "github.com", "cloudflare": "cloudflare.com", "openai": "openai.com",
            "yandex": "yandex.ru", "vk": "vk.com", "ok": "ok.ru", "sberbank": "sberbank.ru",
            "tinkoff": "tbank.ru", "microsoftonline": "microsoftonline.com",
        }
        unicode_host = host
        try:
            unicode_host = host.encode("ascii").decode("idna")
        except (UnicodeError, UnicodeDecodeError):
            pass
        table = str.maketrans({
            "а":"a", "в":"b", "с":"c", "ԁ":"d", "е":"e", "һ":"h", "і":"i",
            "ј":"j", "к":"k", "м":"m", "ո":"n", "о":"o", "р":"p", "ѕ":"s",
            "т":"t", "х":"x", "у":"y", "ԛ":"q", "Α":"a", "Β":"b", "Ε":"e",
            "Ι":"i", "Κ":"k", "Μ":"m", "Ν":"n", "Ο":"o", "Ρ":"p", "Τ":"t",
            "Χ":"x", "Υ":"y",
        })
        skeleton = unicodedata.normalize("NFKC", unicode_host).lower().translate(table)
        labels = [part for part in skeleton.split(".") if part]
        findings = []
        for brand, official in known.items():
            if host == official or host.endswith("." + official):
                continue
            score = 0.0
            matched = ""
            for label in labels[:-1] or labels:
                if len(label) < 2:
                    continue
                candidate_score = SequenceMatcher(None, label, brand).ratio()
                if candidate_score > score:
                    score, matched = candidate_score, label
            if score >= 0.82 and matched != brand:
                findings.append({
                    "brand": brand, "official_domain": official,
                    "matched_label": matched, "similarity": round(score * 100),
                    "reason": "Похожее написание доменного имени",
                })
            elif brand in skeleton and not (host == official or host.endswith("." + official)):
                findings.append({
                    "brand": brand, "official_domain": official,
                    "matched_label": brand, "similarity": None,
                    "reason": "Название бренда присутствует в другом домене",
                })
        findings.sort(key=lambda item: (item["similarity"] or 0), reverse=True)
        return {
            "unicode_domain": unicode_host,
            "is_idn": unicode_host != host or host.startswith("xn--") or ".xn--" in host,
            "homoglyph_normalized_domain": skeleton,
            "warnings": findings[:5],
            "status": "warning" if findings or unicode_host != host else "clear",
            "notice": "Эвристика сходства: возможны ложные срабатывания; это не подтверждение фишинга.",
        }

    def get_domain_reputation(domain):
        api_key = (os.environ.get("VIRUSTOTAL_API_KEY") or "").strip()
        if not api_key:
            return {
                "status": "not_configured", "source": "VirusTotal",
                "message": "Добавьте VIRUSTOTAL_API_KEY в Настройки → API-ключи для проверки репутации.",
            }
        try:
            vt_response = requests.get(
                "https://www.virustotal.com/api/v3/domains/" + quote(domain, safe=""),
                headers={"x-apikey": api_key, "Accept": "application/json"},
                timeout=(4, 8), allow_redirects=False,
            )
            if vt_response.status_code == 200:
                attributes = (vt_response.json().get("data") or {}).get("attributes") or {}
                stats = attributes.get("last_analysis_stats") or {}
                malicious = int(stats.get("malicious") or 0)
                suspicious = int(stats.get("suspicious") or 0)
                harmless = int(stats.get("harmless") or 0)
                undetected = int(stats.get("undetected") or 0)
                return {
                    "status": "reported" if malicious or suspicious else "no_detections",
                    "source": "VirusTotal",
                    "malicious": malicious, "suspicious": suspicious,
                    "harmless": harmless, "undetected": undetected,
                    "reputation": attributes.get("reputation"),
                    "message": "Показатели последнего анализа VirusTotal; отсутствие обнаружений не гарантирует безопасность.",
                }
            if vt_response.status_code == 404:
                return {"status": "not_found", "source": "VirusTotal", "message": "VirusTotal пока не содержит отчёт для этого домена."}
            if vt_response.status_code in (401, 403):
                return {"status": "key_error", "source": "VirusTotal", "message": "VirusTotal отклонил API-ключ или не разрешил запрос."}
            if vt_response.status_code == 429:
                return {"status": "rate_limited", "source": "VirusTotal", "message": "Достигнут лимит запросов VirusTotal. Повторите позже."}
            return {"status": "unavailable", "source": "VirusTotal", "message": "Сервис репутации временно недоступен."}
        except (requests.RequestException, ValueError, TypeError):
            return {"status": "unavailable", "source": "VirusTotal", "message": "Не удалось получить отчёт VirusTotal."}

    current = raw_url if "://" in raw_url else "https://" + raw_url
    chain = []
    session = requests.Session()
    session.trust_env = False
    try:
        for step in range(10):
            parsed, safe_host = validate_public_target(current)
            response = session.get(
                current, allow_redirects=False, stream=True, timeout=(5, 8), verify=True,
                headers={
                    "User-Agent": "OSINT-Panel-Link-Inspector/1.0",
                    "Accept": "*/*", "Range": "bytes=0-0", "Connection": "close",
                },
            )
            status_code = int(response.status_code)
            location = response.headers.get("Location", "")
            chain.append({
                "url": current, "domain": safe_host, "status": status_code,
                "status_text": str(response.reason or ""),
                "location": urljoin(current, location) if location else "",
            })
            response.close()
            if status_code not in (301, 302, 303, 307, 308) or not location:
                break
            next_url = urljoin(current, location)
            validate_public_target(next_url)
            current = next_url

        final_domain = chain[-1]["domain"] if chain else ""
        return jsonify({
            "success": True, "chain": chain,
            "redirects": max(0, len(chain) - 1),
            "final_url": chain[-1]["url"] if chain else current,
            "final_domain": final_domain,
            "lookalike_analysis": inspect_lookalikes(final_domain) if final_domain else {},
            "reputation": get_domain_reputation(final_domain) if final_domain else {},
            "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "notice": "Запросы выполняются сервером только к публичным адресам; тело страницы не загружается.",
        })
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc), "chain": chain}), 400
    except requests.RequestException:
        return jsonify({"success": False, "error": "Ошибка HTTP при проверке URL.", "chain": chain}), 502
    finally:
        session.close()


@app.route("/<path:path>")
def static_files(path):
    """Статика из static/ — только после всех /api и прочих явных маршрутов."""
    return send_from_directory(app.static_folder, path)



# GeoHunter API is registered on the existing Flask app; no second server is created.
class _GeoHunterApiRegistrar:
    def __init__(self, flask_app):
        self.flask_app = flask_app

    def route(self, rule, **options):
        # GeoHunter owns its API endpoints only. Its old root/static routes are
        # intentionally skipped because OSINT Panel serves the page and assets.
        if not rule.startswith("/api/"):
            return lambda view: view
        route_path = "/api/geohunter/" + rule[len("/api/"):]

        def register(view):
            endpoint = options.pop("endpoint", "geohunter_" + view.__name__)
            return self.flask_app.route(route_path, endpoint=endpoint, **options)(view)

        return register

    def errorhandler(self, exception):
        return self.flask_app.errorhandler(exception)


from geohunter.config import settings as _geohunter_settings
from geohunter.routes import register_routes as _register_geohunter_routes

app.config["MAX_CONTENT_LENGTH"] = max(
    app.config.get("MAX_CONTENT_LENGTH") or 0,
    _geohunter_settings.max_content_length,
)
_register_geohunter_routes(_GeoHunterApiRegistrar(app))
register_android_device_routes(app)

if __name__ == "__main__":
    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "static"), exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=False)
