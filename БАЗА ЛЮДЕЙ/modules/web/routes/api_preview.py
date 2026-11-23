"""API: предпросмотр разбора (анкета или обычный текст)."""
from __future__ import annotations

from flask import jsonify, request

from modules.db.find_person_candidates import find_person_candidates
from modules.parser.parse_block import parse_block
from modules.parser.parse_profile import is_structured_profile, parse_profile
from modules.parser.split_blocks import split_blocks


def api_preview():
    body = request.json or {}
    text = body.get("text", "")
    if not str(text).strip():
        return jsonify({"error": "Вставьте текст"}), 400

    if is_structured_profile(text):
        profile = parse_profile(text)
        candidates = find_person_candidates(profile)
        return jsonify({
            "mode": "profile",
            "profile": profile,
            "candidates": candidates,
            "need_confirm": (not profile.get("phone")) or len(candidates) > 1,
        })

    blocks = split_blocks(text)
    preview = [parse_block(b) for b in blocks[:100]]
    return jsonify({"mode": "plain", "blocks": preview, "total": len(blocks)})
