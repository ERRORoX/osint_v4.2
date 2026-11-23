"""Central, privacy-aware persistence for completed OSINT tool executions.

Structured request/response data is stored in SQLite. Uploaded image bytes are
stored as evidence files and replaced in run history with attachment metadata.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import re
from typing import Any

from .attachment_store import MAX_FILE_BYTES, save_attachment_bytes
from .database import save_run

_SECRET_KEYS = {
    "password", "passwords", "passwd", "pass", "secret", "token",
    "accesstoken", "refreshtoken", "apikey", "authorization",
    "cookie", "cookies", "cvv", "cvc", "pin", "pincode",
    "cardnumber", "pan",
}
_PAN_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
_DATA_URL_RE = re.compile(r"^data:image/([a-zA-Z0-9.+-]+);base64,", re.I)


def _luhn(value: str) -> bool:
    digits = [int(char) for char in value if char.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def _redact_pan(text: str) -> str:
    def replace(match):
        candidate = match.group(0)
        digits = "".join(char for char in candidate if char.isdigit())
        if not _luhn(digits):
            return candidate
        return "*" * (len(digits) - 4) + digits[-4:]
    return _PAN_RE.sub(replace, text)


def _image_extension(data: bytes) -> str | None:
    if data.startswith(bytes.fromhex("ffd8ff")):
        return ".jpg"
    if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return ".png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"BM"):
        return ".bmp"
    return None


def _store_image(value: str, filename: str, tool_id: str, investigation_id: str | None,
                 parent_attachment_id: str | None = None, relationship_type: str = "source") -> dict[str, Any]:
    raw = value.strip()
    match = _DATA_URL_RE.match(raw)
    if match:
        raw = raw[match.end():]
    raw = re.sub(r"\s+", "", raw)
    if not raw or len(raw) > (MAX_FILE_BYTES * 4 // 3 + 8192):
        return {"stored": False, "reason": "image payload is empty or exceeds the 25 MB limit"}
    try:
        image_bytes = base64.b64decode(raw, validate=True)
    except (ValueError, binascii.Error):
        return {"stored": False, "reason": "image payload is not valid Base64"}
    extension = _image_extension(image_bytes)
    if not extension:
        return {"stored": False, "reason": "unsupported or unrecognized image format"}
    base_name = str(filename or "source-image").strip()
    if not base_name.lower().endswith(extension):
        base_name = re.sub(r"\.[^.]*$", "", base_name) + extension
    try:
        item = save_attachment_bytes(
            image_bytes,
            base_name,
            investigation_id=investigation_id,
            source_tool=tool_id,
            parent_attachment_id=parent_attachment_id,
            relationship_type=relationship_type,
        )
        return {
            "stored": True,
            "attachment_id": item["id"],
            "original_name": item["original_name"],
            "media_type": item["media_type"],
            "size_bytes": item["size_bytes"],
            "sha256": item["sha256"],
        }
    except Exception as exc:
        return {"stored": False, "reason": str(exc)[:200]}


def _safe_value(value: Any, key: str, tool_id: str, investigation_id: str | None,
                filename: str, parent_attachment_id: str | None = None,
                relationship_type: str = "source") -> Any:
    key_norm = re.sub(r"[^a-z0-9]", "", str(key).lower())
    if (
        key_norm in _SECRET_KEYS
        or key_norm.endswith(("password", "passwd", "secret", "token"))
        or key_norm in {"privatekey", "bearer", "auth"}
    ):
        return "[REDACTED]"
    if isinstance(value, dict):
        local_name = value.get("filename") or value.get("name") or filename
        return {
            str(child_key): _safe_value(child, str(child_key), tool_id, investigation_id, str(local_name or "source-image"),
                        parent_attachment_id, relationship_type)
            for child_key, child in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_safe_value(item, key, tool_id, investigation_id, filename, parent_attachment_id, relationship_type) for item in value]
    if isinstance(value, str):
        stripped = value.strip()
        is_data_image = stripped.lower().startswith("data:image/")
        is_raw_base64_image = (
            key_norm == "imageurl"
            and len(stripped) >= 256
            and re.fullmatch(r"[A-Za-z0-9+/=\s]+", stripped) is not None
        )
        if stripped and (key_norm == "imagebase64" or is_data_image or is_raw_base64_image):
            stored = _store_image(value, filename, tool_id, investigation_id,
                                  parent_attachment_id, relationship_type)
            return {"_type": "image_attachment", **stored}
        value = re.sub(
            r"(?i)\b(password|passwd|api[_-]?key|access[_-]?token|refresh[_-]?token|authorization|cvv|cvc|pin)\s*[:=]\s*([^\s,;]+)",
            lambda match: match.group(1) + "=[REDACTED]",
            value,
        )
        return _redact_pan(value)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return str(value)[:2000]


def record_tool_run(
    tool_id: str,
    params: dict[str, Any] | None,
    result: dict[str, Any] | None,
    error: str | None = None,
    investigation_id: str | None = None,
) -> int:
    """Persist a completed tool run without storing secrets or raw image payloads."""
    source_params = params if isinstance(params, dict) else {}
    filename = str(source_params.get("filename") or source_params.get("name") or "source-image")
    safe_params = _safe_value(source_params, "", tool_id, investigation_id, filename, None, "source")

    def find_attachment_ids(value: Any) -> list[str]:
        found: list[str] = []
        if isinstance(value, dict):
            if value.get("_type") == "image_attachment" and value.get("stored") and value.get("attachment_id"):
                found.append(str(value["attachment_id"]))
            for child in value.values():
                found.extend(find_attachment_ids(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(find_attachment_ids(child))
        return found

    source_ids = find_attachment_ids(safe_params)
    parent_id = source_ids[0] if source_ids else None
    safe_result = _safe_value(
        result, "", tool_id, investigation_id, filename, parent_id, "result"
    ) if result is not None else None
    safe_error = _redact_pan(str(error)) if error else None
    return save_run(tool_id, safe_params, safe_result, safe_error, investigation_id=investigation_id)
