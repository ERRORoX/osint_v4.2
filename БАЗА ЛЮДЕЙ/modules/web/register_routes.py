"""Подключает все маршруты (pages + API) к Flask-приложению."""
from __future__ import annotations

from flask import Flask, jsonify

from modules.web.routes import (
    page_index,
    page_person,
    page_graph,
    page_dashboard,
    api_health,
    api_stats,
    api_analytics,
    api_audit,
    api_batch,
    api_duplicates,
    api_incomplete_people,
    api_search_presets,
    api_people_list,
    api_people_get,
    api_people_create,
    api_people_update,
    api_people_delete,
    api_people_merge,
    api_record_add,
    api_record_update,
    api_record_delete,
    api_import,
    api_import_file,
    api_import_vcf,
    api_preview,
    api_tags_list,
    api_tags_create,
    api_tags_delete,
    api_backup,
    api_export,
    api_media_upload,
    api_media_delete,
    api_avatar,
    api_relationships,
    api_reminders,
    api_extra_phone_add,
    api_extra_phone_delete,
    api_social_add,
    api_social_delete,
    api_alias_add,
    api_alias_delete,
    serve_upload,
)


def register_routes(app: Flask) -> None:
    app.add_url_rule("/", view_func=page_index.page_index)
    app.add_url_rule("/person/<int:person_id>", view_func=page_person.page_person)
    app.add_url_rule("/graph", view_func=page_graph.page_graph)
    app.add_url_rule("/dashboard", view_func=page_dashboard.page_dashboard)

    app.add_url_rule("/api/health", view_func=api_health.api_health)
    app.add_url_rule("/api/stats", view_func=api_stats.api_stats)
    app.add_url_rule("/api/analytics", view_func=api_analytics.api_analytics)
    app.add_url_rule("/api/audit", view_func=api_audit.api_audit_log)
    app.add_url_rule("/api/batch/tags", view_func=api_batch.api_batch_tags, methods=["POST"])
    app.add_url_rule("/api/batch/export", view_func=api_batch.api_batch_export, methods=["POST"])
    app.add_url_rule("/api/duplicates", view_func=api_duplicates.api_duplicates)
    app.add_url_rule("/api/people/incomplete", view_func=api_incomplete_people.api_incomplete_people)
    app.add_url_rule("/api/duplicates/merge", view_func=api_duplicates.api_duplicates_merge, methods=["POST"])
    app.add_url_rule("/api/search-presets", view_func=api_search_presets.api_search_presets)
    app.add_url_rule("/api/search-presets", view_func=api_search_presets.api_search_preset_create, methods=["POST"])
    app.add_url_rule("/api/search-presets/<int:preset_id>", view_func=api_search_presets.api_search_preset_delete, methods=["DELETE"])

    app.add_url_rule("/api/people", view_func=api_people_list.api_people_list, methods=["GET"])
    app.add_url_rule("/api/people", view_func=api_people_create.api_people_create, methods=["POST"])
    app.add_url_rule("/api/people/merge", view_func=api_people_merge.api_people_merge, methods=["POST"])
    app.add_url_rule("/api/people/<int:person_id>", view_func=api_people_get.api_people_get, methods=["GET"])
    app.add_url_rule("/api/people/<int:person_id>", view_func=api_people_update.api_people_update, methods=["PUT"])
    app.add_url_rule("/api/people/<int:person_id>", view_func=api_people_delete.api_people_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/records", view_func=api_record_add.api_record_add, methods=["POST"])
    app.add_url_rule("/api/records/<int:record_id>", view_func=api_record_update.api_record_update, methods=["PUT"])
    app.add_url_rule("/api/records/<int:record_id>", view_func=api_record_delete.api_record_delete, methods=["DELETE"])

    app.add_url_rule("/api/import", view_func=api_import.api_import, methods=["POST"])
    app.add_url_rule("/api/import/file", view_func=api_import_file.api_import_file, methods=["POST"])
    app.add_url_rule("/api/import/vcf", view_func=api_import_vcf.api_import_vcf, methods=["POST"])
    app.add_url_rule("/api/preview", view_func=api_preview.api_preview, methods=["POST"])

    app.add_url_rule("/api/tags", view_func=api_tags_list.api_tags_list, methods=["GET"])
    app.add_url_rule("/api/tags", view_func=api_tags_create.api_tags_create, methods=["POST"])
    app.add_url_rule("/api/tags/<int:tag_id>", view_func=api_tags_delete.api_tags_delete, methods=["DELETE"])

    app.add_url_rule("/api/backup", view_func=api_backup.api_backup, methods=["POST"])
    app.add_url_rule("/api/export", view_func=api_export.api_export, methods=["GET"])

    app.add_url_rule("/api/people/<int:person_id>/media", view_func=api_media_upload.api_media_upload, methods=["POST"])
    app.add_url_rule("/api/media/<int:media_id>", view_func=api_media_delete.api_media_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/avatar", view_func=api_avatar.api_avatar_upload, methods=["POST"])
    app.add_url_rule("/api/people/<int:person_id>/avatar", view_func=api_avatar.api_avatar_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/relationships", view_func=api_relationships.api_relationships_list, methods=["GET"])
    app.add_url_rule("/api/people/<int:person_id>/relationships", view_func=api_relationships.api_relationships_add, methods=["POST"])
    app.add_url_rule("/api/relationships/<int:relationship_id>", view_func=api_relationships.api_relationships_delete, methods=["DELETE"])
    app.add_url_rule("/api/relationships/auto-detect", view_func=api_relationships.api_relationships_auto_detect, methods=["POST"])

    app.add_url_rule("/api/reminders", view_func=api_reminders.api_reminders_list, methods=["GET"])
    app.add_url_rule("/api/people/<int:person_id>/reminders", view_func=api_reminders.api_reminders_add, methods=["POST"])
    app.add_url_rule("/api/reminders/<int:reminder_id>", view_func=api_reminders.api_reminders_update, methods=["PUT"])
    app.add_url_rule("/api/reminders/<int:reminder_id>", view_func=api_reminders.api_reminders_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/phones", view_func=api_extra_phone_add.api_extra_phone_add, methods=["POST"])
    app.add_url_rule("/api/phones/<int:phone_id>", view_func=api_extra_phone_delete.api_extra_phone_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/social", view_func=api_social_add.api_social_add, methods=["POST"])
    app.add_url_rule("/api/social/<int:social_id>", view_func=api_social_delete.api_social_delete, methods=["DELETE"])

    app.add_url_rule("/api/people/<int:person_id>/aliases", view_func=api_alias_add.api_alias_add, methods=["POST"])
    app.add_url_rule("/api/aliases/<int:alias_id>", view_func=api_alias_delete.api_alias_delete, methods=["DELETE"])

    app.add_url_rule("/uploads/<path:subdir>/<path:filename>", view_func=serve_upload.serve_upload)

    @app.errorhandler(413)
    def too_large(_e):
        return jsonify({"error": "Файл слишком большой (лимит 100 МБ)"}), 413
