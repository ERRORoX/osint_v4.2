"""Offline QR/barcode decoder backed by pyzbar and libzbar."""
from __future__ import annotations

from typing import Any
from .base import ToolBase
from .photo_input import decode_image_payload


class ToolPhotoQR(ToolBase):
    @property
    def tool_id(self) -> str:
        return "photo-qr"

    @property
    def name(self) -> str:
        return "Фото: QR/штрихкоды (офлайн)"

    @property
    def description(self) -> str:
        return "Декодирование QR/штрихкодов на изображении (zbar/pyzbar)."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            from pyzbar.pyzbar import decode
        except Exception as exc:
            return {"success": False, "error": f"pyzbar/libzbar недоступны: {exc}"}
        try:
            image = decode_image_payload(params.get("image_base64") or params.get("imageBase64"))
        except ValueError as exc:
            return {"success": False, "error": str(exc)}
        try:
            items = decode(image)
        except Exception as exc:
            return {"success": False, "error": f"QR decode ошибка: {exc}"}
        finally:
            image.close()

        decoded: list[str] = []
        meta: list[dict[str, Any]] = []
        for item in (items or [])[:100]:
            value = (item.data or b"").decode("utf-8", errors="replace").strip()
            if value:
                decoded.append(value[:4096])
            rect = getattr(item, "rect", {}) or {}
            meta.append({
                "type": str(getattr(item, "type", "") or "")[:40],
                "data": value[:4096],
                "rect": {key: int(val) for key, val in dict(rect).items() if key in {"left", "top", "width", "height"}},
            })
        return {
            "success": True,
            "decoded": decoded,
            "count": len(decoded),
            "items": meta,
            "source": "pyzbar/libzbar (offline)",
        }
