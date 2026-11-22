"""Автоматический анализ вероятных теней на фото без нейросетей и внешних API.

Используются только OpenCV и NumPy: локальный контраст яркости, морфология,
контуры и геометрические характеристики. Результат — кандидаты теней,
а не семантическое распознавание объектов.
"""
from __future__ import annotations

import base64
import binascii
import math
from typing import Any


def _encode_overlay(image) -> str:
    import cv2

    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    if not ok:
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(encoded.tobytes()).decode("ascii")


def analyze_shadow_image(image_base64: str) -> dict[str, Any]:
    """Find elongated locally-dark regions and return an annotated preview."""
    try:
        import cv2
        import numpy as np
    except ImportError as exc:  # pragma: no cover - deployment dependency
        return {"success": False, "error": "Для анализа теней нужен opencv-python-headless и numpy."}

    value = (image_base64 or "").strip()
    if value.startswith("data:"):
        value = value.split(",", 1)[-1]
    if not value:
        return {"success": False, "error": "Не передано изображение."}

    try:
        raw = base64.b64decode(value, validate=False)
        array = np.frombuffer(raw, dtype=np.uint8)
        image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    except (ValueError, binascii.Error):
        image = None
    if image is None:
        return {"success": False, "error": "Не удалось декодировать изображение."}

    original_h, original_w = image.shape[:2]
    if original_w < 32 or original_h < 32:
        return {"success": False, "error": "Изображение слишком маленькое для анализа теней."}

    scale = min(1.0, 1280.0 / max(original_w, original_h))
    if scale < 1.0:
        image = cv2.resize(image, (round(original_w * scale), round(original_h * scale)), interpolation=cv2.INTER_AREA)

    h, w = image.shape[:2]
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    luminance = lab[:, :, 0]
    # Local illumination estimate: shadows are often darker than their nearby surface.
    local_light = cv2.GaussianBlur(luminance, (0, 0), sigmaX=max(9.0, min(w, h) / 55.0))
    ratio = luminance.astype(np.float32) / (local_light.astype(np.float32) + 1.0)
    darkness = (ratio < 0.76) & (local_light > 58) & (luminance > 18)
    mask = (darkness.astype(np.uint8) * 255)

    kernel_size = max(3, (min(w, h) // 180) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    image_area = float(w * h)
    min_area = max(90.0, image_area * 0.001)
    max_area = image_area * 0.32
    candidates: list[dict[str, Any]] = []
    accepted_contours = []

    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < min_area or area > max_area:
            continue
        x, y, bw, bh = cv2.boundingRect(contour)
        if bw < 8 or bh < 8:
            continue
        points = contour.reshape(-1, 2).astype(np.float32)
        if len(points) < 5:
            continue
        mean, eigenvectors, eigenvalues = cv2.PCACompute2(points, mean=None)
        major = eigenvectors[0]
        angle = (math.degrees(math.atan2(float(major[1]), float(major[0]))) + 180.0) % 180.0
        elongation = float(eigenvalues[0, 0] / max(float(eigenvalues[1, 0]), 1e-6))
        region = luminance[y:y + bh, x:x + bw]
        local_region = local_light[y:y + bh, x:x + bw]
        contrast = max(0.0, float(local_region.mean() - region.mean()))
        # Heuristic ranking only; this is not a probability that a region is a shadow.
        shape_score = min(1.0, max(0.0, (elongation - 1.0) / 5.0))
        contrast_score = min(1.0, contrast / 70.0)
        score = round(100.0 * (0.55 * shape_score + 0.45 * contrast_score), 1)
        candidates.append({
            "id": len(candidates) + 1,
            "bbox": {"x": int(x / scale), "y": int(y / scale), "width": int(bw / scale), "height": int(bh / scale)},
            "center": {"x": round(float(mean[0, 0] / scale), 1), "y": round(float(mean[0, 1] / scale), 1)},
            "area_px": int(area / (scale * scale)),
            "orientation_deg_image": round(angle, 1),
            "elongation": round(elongation, 2),
            "contrast": round(contrast, 1),
            "heuristic_score": score,
        })
        accepted_contours.append(contour)

    candidates.sort(key=lambda item: (item["heuristic_score"], item["area_px"]), reverse=True)
    candidates = candidates[:8]

    preview = image.copy()
    if accepted_contours:
        cv2.drawContours(preview, accepted_contours, -1, (0, 190, 255), 2)
        for candidate in candidates:
            cx = round(candidate["center"]["x"] * scale)
            cy = round(candidate["center"]["y"] * scale)
            cv2.circle(preview, (cx, cy), 4, (40, 220, 255), -1)
            cv2.putText(preview, f"#{candidate['id']}", (cx + 6, cy - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (40, 220, 255), 1, cv2.LINE_AA)

    note = (
        "Найдены области, похожие на тени по локальному затемнению и форме. "
        "Проверьте выделения визуально: тёмные объекты, асфальт и фасады тоже могут попасть в кандидаты."
        if candidates else
        "Автоматически выделить убедительные кандидаты теней не удалось. Это не означает, что теней на снимке нет."
    )
    return {
        "success": True,
        "mode": "classical-computer-vision",
        "method": "local-luminance-ratio + morphology + contours + PCA",
        "image": {"width": original_w, "height": original_h},
        "analysis_size": {"width": w, "height": h},
        "candidate_count": len(candidates),
        "candidates": candidates,
        "overlay": _encode_overlay(preview),
        "note": note,
        "limitations": [
            "Это поиск кандидатов по яркости и геометрии, не распознавание объектов.",
            "Направление указано в координатах изображения; без ориентации камеры его нельзя считать азимутом относительно севера.",
            "Пиксели нельзя перевести в метры без масштаба или известного размера объекта.",
            "Точный угол высоты Солнца нельзя надёжно вывести только из одной тени без известной геометрии объекта.",
        ],
    }
