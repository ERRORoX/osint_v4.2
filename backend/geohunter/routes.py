"""API routes for GeoHunter."""
from __future__ import annotations

import base64
import io
import json
import logging
import math
import re
from datetime import datetime
from typing import Any
import requests
from flask import jsonify, request, Response, send_file
from PIL import Image

from .config import settings
from .exceptions import ValidationError, ProcessingError
from .modules.reverse_search import build_reverse_response
from .modules.search_queries import build_queries, build_search_results
from .services import (
    compute_sun_position,
    exif_has_metadata,
    extract_camera_info,
    extract_dates,
    build_gps_response,
    extract_privacy_warnings,
    extract_shooting_params,
    extract_software_info,
    process_exif_data,
)
from .tools import run_tool
from db.graph_store import list_investigations
from db.run_recorder import record_tool_run

logger = logging.getLogger(__name__)


def register_routes(app) -> None:
    """Register all routes with the Flask app."""

    def record_custom_run(tool_id: str, params: dict, result: dict, error: str | None = None) -> None:
        try:
            record_tool_run(
                tool_id,
                params,
                result if not error else None,
                error,
                investigation_id=list_investigations().get("active_id"),
            )
        except Exception:
            logger.exception("Could not persist GeoHunter operation: %s", tool_id)

    @app.errorhandler(413)
    def payload_too_large(_e):
        return jsonify(
            {"success": False, "error": f"Тело запроса больше лимита (MAX_UPLOAD_MB={int(settings.max_upload_mb)} МБ)."}
        ), 413

    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify({"success": False, "error": e.message}), e.status_code

    @app.errorhandler(ProcessingError)
    def handle_processing_error(e):
        return jsonify({"success": False, "error": e.message}), e.status_code

    @app.route("/api/exif", methods=["POST"])
    def api_photo_exif():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        
        if not image_b64:
            raise ValidationError("imageBase64 обязателен")

        exiftool_enabled = data.get("exiftool")
        exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
        geocode_enabled = data.get("geocode") is not False

        raw_fn = data.get("filename") or data.get("name") or ""
        safe_filename = None
        if isinstance(raw_fn, str):
            base = raw_fn.strip().replace("\\", "/").split("/")[-1]
            if base and ".." not in base and "\x00" not in base:
                safe_filename = base[:240]

        try:
            res = process_exif_data(image_b64, safe_filename, exiftool_enabled, geocode_enabled)
        except ProcessingError as e:
            raise e
        except Exception as e:
            logger.error(f"EXIF processing error: {e}")
            raise ProcessingError(str(e))

        gps_out = build_gps_response(res, geocode_enabled=geocode_enabled)

        exif_summary = res.get("exif_summary") if isinstance(res.get("exif_summary"), dict) else {}
        camera = extract_camera_info(exif_summary)
        dates = extract_dates(exif_summary)
        software = extract_software_info(exif_summary)
        shooting = extract_shooting_params(exif_summary)
        privacy = extract_privacy_warnings(exif_summary, gps_out)

        et_full = res.get("exiftool")
        exiftool_lite = None
        if isinstance(et_full, dict):
            exiftool_lite = {}
            if et_full.get("error"):
                exiftool_lite["error"] = et_full["error"]
            if et_full.get("skipped") or et_full.get("ok") is False:
                exiftool_lite["skipped"] = True

        exiftool_tag_count = None
        if isinstance(et_full, dict) and isinstance(et_full.get("record"), dict):
            exiftool_tag_count = len(et_full["record"])

        has_meta = exif_has_metadata(
            camera=camera,
            dates=dates,
            shooting=shooting,
            software=software,
            gps=gps_out,
            exiftool_tag_count=exiftool_tag_count,
        )

        response_data = {
            "success": True,
            "has_metadata": has_meta,
            "gps": gps_out,
            "camera": camera,
            "dates": dates,
            "software": software,
            "shooting": shooting,
            "privacy": privacy,
            "sun": compute_sun_position(gps_out, dates),
            "hashes": res.get("hashes"),
            "perceptual": res.get("perceptual"),
            "meta": res.get("meta"),
            "file_stats": res.get("file_stats"),
            "exiftool_tag_count": exiftool_tag_count,
            "exiftool": exiftool_lite if exiftool_lite else None,
        }
        record_custom_run("photo-exif", {
            "filename": safe_filename or "",
            "imageBase64": image_b64,
            "geocode": geocode_enabled,
            "exiftool": exiftool_enabled,
        }, response_data)
        return jsonify(response_data)

    @app.route("/api/exif/strip", methods=["POST"])
    def api_photo_exif_strip():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            raise ValidationError("imageBase64 обязателен")
        try:
            s = str(image_b64).strip()
            if s.startswith("data:"):
                comma = s.find(",")
                if comma != -1:
                    s = s[comma + 1 :]
            raw = base64.b64decode(s, validate=False)
            with Image.open(io.BytesIO(raw)) as img:
                img.load()
                fmt = (img.format or "PNG").upper()
                out = io.BytesIO()
                save_fmt = "JPEG" if fmt in {"JPG", "JPEG"} else "PNG"
                if save_fmt == "JPEG":
                    img.convert("RGB").save(out, format="JPEG", quality=92, optimize=True)
                    mime, fname = "image/jpeg", "clean.jpg"
                else:
                    img.save(out, format="PNG", optimize=True)
                    mime, fname = "image/png", "clean.png"
            out.seek(0)
            return send_file(out, mimetype=mime, as_attachment=True, download_name=fname)
        except Exception as e:
            logger.error(f"EXIF strip error: {e}")
            raise ProcessingError(str(e))

    @app.route("/api/exif/exiftool/json", methods=["POST"])
    def api_photo_exif_exiftool_json():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            raise ValidationError("imageBase64 обязателен")

        exiftool_enabled = data.get("exiftool")
        exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
        geocode_enabled = data.get("geocode") is not False
        raw_fn = data.get("filename") or data.get("name") or ""
        safe_filename = None
        if isinstance(raw_fn, str):
            base = raw_fn.strip().replace("\\", "/").split("/")[-1]
            if base and ".." not in base and "\x00" not in base:
                safe_filename = base[:240]

        try:
            res = process_exif_data(image_b64, safe_filename, exiftool_enabled, geocode_enabled)
        except ProcessingError as e:
            raise e

        et_full = res.get("exiftool")
        if not isinstance(et_full, dict) or et_full.get("skipped") or et_full.get("error"):
            raise ProcessingError((et_full or {}).get("error") or "ExifTool недоступен")
        record = et_full.get("record") if isinstance(et_full.get("record"), dict) else None
        if record is None:
            raise ProcessingError("ExifTool record отсутствует")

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
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            raise ValidationError("imageBase64 обязателен")

        exiftool_enabled = data.get("exiftool")
        exiftool_enabled = True if exiftool_enabled is None else bool(exiftool_enabled)
        geocode_enabled = data.get("geocode") is not False
        raw_fn = data.get("filename") or data.get("name") or ""
        safe_filename = None
        if isinstance(raw_fn, str):
            base = raw_fn.strip().replace("\\", "/").split("/")[-1]
            if base and ".." not in base and "\x00" not in base:
                safe_filename = base[:240]

        try:
            res = process_exif_data(image_b64, safe_filename, exiftool_enabled, geocode_enabled)
        except ProcessingError as e:
            raise e

        et_full = res.get("exiftool")
        if not isinstance(et_full, dict) or et_full.get("skipped") or et_full.get("error"):
            raise ProcessingError((et_full or {}).get("error") or "ExifTool недоступен")

        txt = (et_full.get("formatted_text") or "").strip()
        if not txt:
            rec = et_full.get("record") if isinstance(et_full.get("record"), dict) else {}
            lines = []
            for k, v in rec.items():
                try:
                    vv = (
                        v.get("val")
                        if isinstance(v, dict) and "val" in v
                        else (v.get("value") if isinstance(v, dict) and "value" in v else v)
                    )
                except Exception:
                    vv = v
                lines.append(f"{k}: {vv}")
            txt = "\n".join(lines) or "Метаданные не найдены."

        fname = "exiftool.txt"
        if safe_filename:
            stem = safe_filename.rsplit(".", 1)[0]
            if stem:
                fname = f"{stem}.exiftool.txt"

        resp = Response(txt, mimetype="text/plain; charset=utf-8")
        resp.headers["Content-Disposition"] = f'attachment; filename="{fname}"'
        return resp

    @app.route("/api/reverse-search", methods=["POST"])
    def api_photo_reverse_search():
        data = request.get_json(silent=True) or {}
        image_url = (data.get("imageUrl") or data.get("image_url") or "").strip()
        result = build_reverse_response(image_url or None)
        record_custom_run("photo-reverse-search", {"image_url": image_url}, result)
        return jsonify(result)

    @app.route("/api/search", methods=["POST"])
    def api_photo_web_search():
        """Поисковые запросы и ссылки на Google/Yandex/DuckDuckGo/Bing."""
        data = request.get_json(silent=True) or {}
        raw_queries = data.get("queries")
        if isinstance(raw_queries, list) and raw_queries:
            queries = [str(q).strip() for q in raw_queries if str(q).strip()][:12]
        else:
            exif_ctx = data.get("exif") if isinstance(data.get("exif"), dict) else None
            ocr_ctx = data.get("ocr") if isinstance(data.get("ocr"), dict) else None
            queries = build_queries(exif=exif_ctx, ocr=ocr_ctx)
        response_data = {"success": True, "queries": queries, "results": build_search_results(queries)}
        record_custom_run("photo-web-search", {"queries": queries}, response_data)
        return jsonify(response_data)

    @app.route("/api/export-report", methods=["POST"])
    def api_photo_export_report():
        data = request.get_json(silent=True) or {}
        results = data.get("results") or {}
        search_results = data.get("searchResults") or []
        image_url = (data.get("imageUrl") or "").strip()
        lines = ["# GeoHunter — отчёт по фото", ""]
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

    @app.route("/api/export-json", methods=["POST"])
    def api_export_json():
        """Полный дамп результатов анализа в один JSON-файл."""
        data = request.get_json(silent=True) or {}
        payload = {
            "geoHunterExport": 1,
            "imageUrl": (data.get("imageUrl") or "").strip(),
            "uploadFileName": data.get("uploadFileName"),
            "results": data.get("results") if isinstance(data.get("results"), dict) else {},
            "searchResults": data.get("searchResults") if isinstance(data.get("searchResults"), list) else [],
            "reverseLinks": data.get("reverseLinks"),
        }
        body = json.dumps(payload, ensure_ascii=False, indent=2)
        resp = Response(body, mimetype="application/json; charset=utf-8")
        resp.headers["Content-Disposition"] = 'attachment; filename="geohunter-export.json"'
        return resp

    @app.route("/api/ocr", methods=["POST"])
    def api_photo_ocr():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            raise ValidationError("OCR офлайн: передайте imageBase64.")
        lang = (data.get("lang") or "eng+rus").strip()
        res = run_tool("photo-ocr", {"image_base64": image_b64, "lang": lang})
        if not res.get("success"):
            raise ProcessingError(res.get("error") or "OCR ошибка")
        return jsonify(res)

    @app.route("/api/qr-barcode", methods=["POST"])
    def api_photo_qr():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            raise ValidationError("QR офлайн: передайте imageBase64.")
        res = run_tool("photo-qr", {"image_base64": image_b64})
        if not res.get("success"):
            raise ProcessingError(res.get("error") or "QR ошибка")
        return jsonify(res)

    @app.route("/api/forensics/ela", methods=["POST"])
    def api_photo_ela():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        quality = data.get("quality", 90)
        scale = data.get("scale", 20.0)
        res = run_tool("photo-forensics", {"image_base64": image_b64, "quality": quality, "scale": scale})
        return jsonify(res)

    @app.route("/api/forensics/noise", methods=["POST"])
    def api_photo_noise():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        res = run_tool("photo-noise", {"image_base64": image_b64})
        return jsonify(res)

    @app.route("/api/forensics/stego", methods=["POST"])
    def api_photo_stego():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        res = run_tool("photo-stego", {"image_base64": image_b64})
        return jsonify(res)

    @app.route("/api/forensics/faces", methods=["POST"])
    def api_photo_faces():
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        res = run_tool("photo-faces", {"image_base64": image_b64})
        return jsonify(res)

    @app.route("/api/forensics/sun")
    def api_photo_sun():
        res = run_tool("photo-sun", {
            "lat": request.args.get("lat"),
            "lon": request.args.get("lon"),
            "dt": request.args.get("dt")
        })
        return jsonify(res)

    @app.route("/api/forensics/shadow-solve", methods=["POST"])
    def api_photo_shadow_solve():
        """Полностью автоматический офлайн-анализ вероятных теней на изображении."""
        data = request.get_json(silent=True) or {}
        image_b64 = data.get("imageBase64") or data.get("image_base64") or ""
        if not image_b64:
            return jsonify({"success": False, "error": "Не передано изображение."}), 200

        try:
            from .modules.shadow_cv import analyze_shadow_image
            result = analyze_shadow_image(image_b64)
            if not result.get("success"):
                return jsonify(result), 200

            exif_data = data.get("exif") if isinstance(data.get("exif"), dict) else {}
            gps = exif_data.get("gps") if isinstance(exif_data.get("gps"), dict) else None
            dates = exif_data.get("dates") if isinstance(exif_data.get("dates"), dict) else None
            sun = compute_sun_position(gps, dates) if gps and dates else None
            result["sun"] = sun
            result["exif"] = {
                "gps_available": bool(gps and gps.get("latitude") is not None and gps.get("longitude") is not None),
                "datetime": (
                    (dates.get("DateTimeOriginal") or dates.get("DateTime") or dates.get("DateTimeDigitized"))
                    if dates else None
                ),
            }
            if not gps:
                result["metadata_note"] = "GPS в EXIF не найден: положение Солнца для конкретной точки не рассчитано."
            elif not dates:
                result["metadata_note"] = "Дата съёмки в EXIF не найдена: положение Солнца не рассчитано."
            return jsonify(result)
        except Exception as e:
            logger.exception("Automatic shadow analysis failed")
            return jsonify({"success": False, "error": str(e)}), 200


    @app.route("/api/geonames/search", methods=["POST"])
    def api_geonames_search():
        """Search public geographic features via GeoNames (user-supplied free username)."""
        data = request.get_json(silent=True) or {}
        query = data.get("query")
        username = data.get("username")
        if not isinstance(query, str):
            raise ValidationError("Введите название места (от 2 до 120 символов).")
        query = query.strip()
        if not 2 <= len(query) <= 120:
            raise ValidationError("Введите название места (от 2 до 120 символов).")
        if not isinstance(username, str):
            raise ValidationError("Укажите имя пользователя GeoNames (бесплатный аккаунт).")
        username = username.strip()
        if not 3 <= len(username) <= 40:
            raise ValidationError("Укажите имя пользователя GeoNames (бесплатный аккаунт).")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", username):
            raise ValidationError("Имя пользователя GeoNames содержит недопустимые символы.")
        try:
            response = requests.get(
                "https://api.geonames.org/searchJSON",
                params={"q": query, "maxRows": 12, "style": "SHORT", "username": username},
                headers={"User-Agent": settings.user_agent},
                timeout=12,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException:
            raise ProcessingError("GeoNames недоступен. Проверьте подключение к интернету и повторите запрос.")
        except ValueError:
            raise ProcessingError("GeoNames вернул некорректный ответ.")
        if not isinstance(payload, dict):
            raise ProcessingError("GeoNames вернул неожиданный формат данных.")
        if payload.get("status"):
            status_data = payload.get("status")
            message = (
                status_data.get("message")
                if isinstance(status_data, dict)
                else str(status_data)
            )
            raise ProcessingError(str(message or "Ошибка GeoNames")[:240])
        rows = payload.get("geonames") if isinstance(payload.get("geonames"), list) else []
        results = []
        for item in rows[:12]:
            if not isinstance(item, dict):
                continue
            try:
                lat, lon = float(item["lat"]), float(item["lng"])
            except (KeyError, TypeError, ValueError):
                continue
            results.append({
                "id": item.get("geonameId"),
                "name": item.get("name") or "",
                "toponym": item.get("toponymName") or "",
                "feature": item.get("fclName") or item.get("fcodeName") or "",
                "admin": item.get("adminName1") or "",
                "country": item.get("countryName") or "",
                "country_code": item.get("countryCode") or "",
                "latitude": lat,
                "longitude": lon,
                "population": item.get("population") or 0,
            })
        return jsonify({"success": True, "query": query, "count": len(results), "results": results})

    @app.route("/api/ui/host-os")
    def api_host_os():
        try:
            import platform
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
