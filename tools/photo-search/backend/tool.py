"""
Инструмент: Поиск по фотографии (анализ + подготовка к reverse image search).
Только офлайн-анализ: метаданные, EXIF, хэши (md5/sha/ahash/dhash).
"""

from __future__ import annotations

import base64
import hashlib
import io
import math
import os
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image, ImageChops, TiffImagePlugin

from tools.base import ToolBase


MAX_IMAGE_BYTES = 12 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000


def _run_exif_inspector_module(
    raw: bytes,
    filename: str | None,
    params: dict[str, Any],
) -> dict[str, Any] | None:
    """Опционально: полный дамп через ExifTool + модуль tools/exif_inspector."""
    # tool.py is <repo>/tools/photo-search/backend/tool.py; parents[2] is <repo>/tools.
    tools_dir = Path(__file__).resolve().parents[2]
    t = str(tools_dir)
    if t not in sys.path:
        sys.path.insert(0, t)
    try:
        import exif_inspector as ei  # noqa: PLC0415
    except ImportError as e:
        return {"ok": False, "skipped": True, "error": str(e)}

    if not ei.exiftool_installed():
        return {
            "ok": False,
            "skipped": True,
            "error": "exiftool не найден в PATH (установите libimage-exiftool-perl или аналог).",
        }
    if params.get("exiftool") is False:
        return {"ok": False, "skipped": True, "error": "Расширенный режим отключён (exiftool=false)."}

    ext = ".jpg"
    if filename and "." in filename:
        suf = "." + filename.rsplit(".", 1)[-1].lower()
        if len(suf) <= 8:
            ext = suf

    tmp_path: str | None = None
    try:
        fd, tmp_path = tempfile.mkstemp(suffix=ext)
        os.write(fd, raw)
        os.close(fd)
        return ei.analyze_image_path(tmp_path, geocode=bool(params.get("geocode")))
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def _strip_data_url(s: str) -> str:
    s = (s or "").strip()
    if s.startswith("data:"):
        comma = s.find(",")
        if comma != -1:
            return s[comma + 1 :]
    return s


def _hashes(data: bytes) -> dict[str, str]:
    return {
        "md5": hashlib.md5(data).hexdigest(),
        "sha1": hashlib.sha1(data).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def _crc32_hex(data: bytes) -> str:
    return f"{zlib.crc32(data) & 0xFFFFFFFF:08x}"


def _shannon_entropy(data: bytes) -> float:
    """Бит на байт; ~8 для шифротекста/шума, ниже для сильно сжатых изображений."""
    if not data:
        return 0.0
    n = len(data)
    counts = Counter(data)
    return round(-sum((c / n) * math.log2(c / n) for c in counts.values()), 4)


def _mime_from_magic(data: bytes) -> str:
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if len(data) >= 6 and data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if len(data) >= 2 and data[:2] == b"BM":
        return "image/bmp"
    if len(data) >= 4 and data[:4] in (b"II*\x00", b"MM\x00*"):
        return "image/tiff"
    return "application/octet-stream"


def _ahash(img: Image.Image, size: int = 8) -> str:
    g = img.convert("L").resize((size, size))
    px = list(g.getdata())
    avg = sum(px) / len(px)
    bits = "".join("1" if p >= avg else "0" for p in px)
    return f"ahash{size}_" + hex(int(bits, 2))[2:].zfill((size * size + 3) // 4)


def _phash(img: Image.Image, hash_size: int = 8, highfreq_factor: int = 4) -> str:
    """Perceptual DCT hash for finding visually similar images."""
    import math

    size = hash_size * highfreq_factor
    pixels = list(img.convert("L").resize((size, size), Image.Resampling.LANCZOS).getdata())
    matrix = [pixels[y * size:(y + 1) * size] for y in range(size)]
    # Precompute the cosine basis once for this image.
    basis = [
        [math.cos((2 * x + 1) * u * math.pi / (2 * size)) for x in range(size)]
        for u in range(hash_size)
    ]
    coeffs = []
    for v in range(hash_size):
        for u in range(hash_size):
            total = 0.0
            for y in range(size):
                cy = basis[v][y]
                row = matrix[y]
                for x in range(size):
                    total += row[x] * basis[u][x] * cy
            coeffs.append(total)
    # Exclude the DC coefficient from the median so brightness does not
    # dominate the threshold; retain it in the output bit string.
    median_values = sorted(coeffs[1:])
    median = median_values[len(median_values) // 2]
    bits = "".join("1" if value > median else "0" for value in coeffs)
    return f"phash{hash_size}_" + hex(int(bits, 2))[2:].zfill((hash_size * hash_size + 3) // 4)


def _dhash(img: Image.Image, size: int = 8) -> str:
    g = img.convert("L").resize((size + 1, size))
    px = list(g.getdata())
    bits = []
    for y in range(size):
        row = px[y * (size + 1) : (y + 1) * (size + 1)]
        for x in range(size):
            bits.append("1" if row[x] > row[x + 1] else "0")
    bitstr = "".join(bits)
    return f"dhash{size}_" + hex(int(bitstr, 2))[2:].zfill((size * size + 3) // 4)


def _to_float_ratio(x: Any) -> float:
    if isinstance(x, (int, float)):
        return float(x)
    if isinstance(x, TiffImagePlugin.IFDRational):
        return float(x)
    if hasattr(x, "numerator") and hasattr(x, "denominator"):
        try:
            d = float(x.denominator)
            return float(x.numerator) / d if d else 0.0
        except Exception:
            return 0.0
    if isinstance(x, (tuple, list)) and len(x) == 2:
        try:
            a, b = float(x[0]), float(x[1])
            return a / b if b else 0.0
        except Exception:
            return 0.0
    return 0.0


def _dms_to_decimal(dms: Any, ref: Any) -> float | None:
    if not dms or ref is None:
        return None
    try:
        parts = list(dms) if isinstance(dms, (tuple, list)) else [dms]
        if len(parts) < 3:
            return None
        dd = _to_float_ratio(parts[0]) + _to_float_ratio(parts[1]) / 60.0 + _to_float_ratio(parts[2]) / 3600.0
        r = str(ref).strip().upper()[:1]
        if r in ("S", "W"):
            dd = -dd
        return round(dd, 6)
    except Exception:
        return None


def _gps_from_exif(exif: Any) -> dict[str, Any] | None:
    if not exif:
        return None
    tag_map = {v: k for k, v in ExifTags.TAGS.items()}
    gps_id = tag_map.get("GPSInfo")
    if not gps_id or gps_id not in exif:
        return None
    raw = exif.get(gps_id)
    if not isinstance(raw, dict):
        return None
    gps = {ExifTags.GPSTAGS.get(t, str(t)): raw[t] for t in raw}
    lat = _dms_to_decimal(gps.get("GPSLatitude"), gps.get("GPSLatitudeRef"))
    lon = _dms_to_decimal(gps.get("GPSLongitude"), gps.get("GPSLongitudeRef"))
    if lat is None or lon is None:
        return {"raw_tags": len(gps), "note": "GPSInfo есть, но координаты не удалось разобрать."}
    return {
        "latitude": lat,
        "longitude": lon,
        "note": "Приблизительное место съёмки по EXIF. Может содержать персональные данные — не публикуйте без необходимости.",
    }


def _json_safe(obj: Any, depth: int = 0) -> Any:
    if depth > 24:
        return "<max-depth>"
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, int) and not isinstance(obj, bool):
        return obj
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, TiffImagePlugin.IFDRational):
        try:
            return float(obj)
        except Exception:
            return str(obj)
    if isinstance(obj, bytes):
        return obj.decode("utf-8", errors="replace")[:8000]
    if isinstance(obj, (tuple, list)):
        return [_json_safe(x, depth + 1) for x in obj]
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            key = ExifTags.TAGS.get(k, str(k)) if isinstance(k, int) else str(k)
            out[str(key)] = _json_safe(v, depth + 1)
        return out
    if hasattr(obj, "numerator") and hasattr(obj, "denominator"):
        try:
            d = float(obj.denominator)
            return float(obj.numerator) / d if d else 0.0
        except Exception:
            return str(obj)
    return str(obj)[:4000]


def _exif_dict(img: Image.Image) -> dict[str, Any]:
    out: dict[str, Any] = {}
    try:
        exif = img.getexif()
    except Exception:
        exif = None
    if not exif:
        return out

    tag_map = {v: k for k, v in ExifTags.TAGS.items()}
    gps_tag_id = tag_map.get("GPSInfo")

    for k, v in exif.items():
        name = ExifTags.TAGS.get(k, str(k))
        try:
            if isinstance(v, bytes):
                out[name] = v.decode("utf-8", errors="replace")
            else:
                out[name] = v
        except Exception:
            out[name] = str(v)

    try:
        if gps_tag_id and gps_tag_id in exif:
            gps_raw = exif.get(gps_tag_id)
            if isinstance(gps_raw, dict):
                gps_named = {ExifTags.GPSTAGS.get(t, str(t)): gps_raw[t] for t in gps_raw}
                out["GPSInfo"] = gps_named
    except Exception:
        pass

    return _json_safe(out)


_SUMMARY_KEYS = (
    "Make",
    "Model",
    "LensModel",
    "Software",
    "DateTime",
    "DateTimeOriginal",
    "DateTimeDigitized",
    "Artist",
    "Copyright",
    "Orientation",
    "ISOSpeedRatings",
    "PhotographicSensitivity",
    "ExposureTime",
    "FNumber",
    "FocalLength",
    "Flash",
    "WhiteBalance",
    "ImageUniqueID",
    "BodySerialNumber",
)


def _exif_summary(flat_exif: dict[str, Any]) -> dict[str, Any]:
    s: dict[str, Any] = {}
    for key in _SUMMARY_KEYS:
        if key not in flat_exif:
            continue
        val = flat_exif[key]
        if val in (None, ""):
            continue
        if isinstance(val, list) and len(val) == 0:
            continue
        if isinstance(val, dict) and key != "GPSInfo":
            continue
        if isinstance(val, list) and len(val) > 12:
            continue
        s[key] = val
    return s


def _collect_extra_meta(img: Image.Image, raw: bytes) -> dict[str, Any]:
    n_frames = int(getattr(img, "n_frames", 1) or 1)
    mode = img.mode or ""
    has_alpha = mode in ("RGBA", "LA", "PA") or "transparency" in (img.info or {})
    icc = (img.info or {}).get("icc_profile")
    xmp = (img.info or {}).get("XML:com.adobe.xmp")
    w, h = img.size
    return {
        "megapixels": round((w * h) / 1_000_000, 3),
        "frame_count": n_frames,
        "animated": n_frames > 1,
        "has_alpha": bool(has_alpha),
        "has_icc_profile": bool(icc),
        "has_xmp": bool(xmp),
        "compression": (img.info or {}).get("compression"),
        "dpi": _json_safe((img.info or {}).get("dpi")),
    }


def _hamming_distance(hash_a: str, hash_b: str) -> int:
    """Return bit distance between two compatible hexadecimal perceptual hashes."""
    try:
        prefix_a, value_a = hash_a.split("_", 1)
        prefix_b, value_b = hash_b.split("_", 1)
        if prefix_a != prefix_b or len(value_a) != len(value_b):
            raise ValueError("Несовместимые perceptual hash.")
        return (int(value_a, 16) ^ int(value_b, 16)).bit_count()
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("Некорректный perceptual hash.") from exc


def _compare_image_collection(items: Any, threshold: Any = 10) -> dict[str, Any]:
    """Compare a bounded collection locally; no network access is performed."""
    if not isinstance(items, list) or len(items) < 2:
        return {"success": False, "error": "Для сравнения загрузите минимум 2 изображения."}
    if len(items) > 20:
        return {"success": False, "error": "За один запуск можно сравнить не более 20 изображений."}
    try:
        distance_limit = int(threshold)
    except (TypeError, ValueError):
        return {"success": False, "error": "Порог сходства должен быть числом от 0 до 32."}
    if distance_limit < 0 or distance_limit > 32:
        return {"success": False, "error": "Порог сходства должен быть числом от 0 до 32."}

    records: list[dict[str, Any]] = []
    total_bytes = 0
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            return {"success": False, "error": f"Элемент {index + 1}: неверный формат."}
        encoded = _strip_data_url(str(item.get("image_base64") or ""))
        if not encoded or len(encoded) > ((MAX_IMAGE_BYTES + 2) // 3) * 4 + 8:
            return {"success": False, "error": f"Изображение {index + 1}: пустое или превышает лимит 12 MB."}
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error):
            return {"success": False, "error": f"Изображение {index + 1}: некорректный Base64."}
        if not raw or len(raw) > MAX_IMAGE_BYTES:
            return {"success": False, "error": f"Изображение {index + 1}: пустой файл или превышен лимит 12 MB."}
        total_bytes += len(raw)
        if total_bytes > 48 * 1024 * 1024:
            return {"success": False, "error": "Общий размер коллекции превышает 48 MB."}
        if not _mime_from_magic(raw).startswith("image/"):
            return {"success": False, "error": f"Изображение {index + 1}: формат не распознан."}
        try:
            with Image.open(io.BytesIO(raw)) as image:
                width, height = image.size
                if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                    return {"success": False, "error": f"Изображение {index + 1}: превышен лимит 40 мегапикселей."}
                image.load()
                perceptual_hash = _phash(image, 8)
        except Exception as exc:
            return {"success": False, "error": f"Изображение {index + 1}: не удалось прочитать файл ({exc})."}
        records.append({
            "index": index,
            "filename": str(item.get("filename") or f"image_{index + 1}")[:255],
            "sha256": hashlib.sha256(raw).hexdigest(),
            "phash": perceptual_hash,
            "width": width,
            "height": height,
            "bytes": len(raw),
        })

    matches: list[dict[str, Any]] = []
    for left in range(len(records)):
        for right in range(left + 1, len(records)):
            a, b = records[left], records[right]
            distance = _hamming_distance(a["phash"], b["phash"])
            exact = a["sha256"] == b["sha256"]
            if exact or distance <= distance_limit:
                matches.append({
                    "first": a["index"],
                    "second": b["index"],
                    "first_filename": a["filename"],
                    "second_filename": b["filename"],
                    "type": "exact" if exact else "visual",
                    "phash_distance": distance,
                    "similarity_percent": round((1 - distance / 64) * 100, 1),
                })

    return {
        "success": True,
        "mode": "local_collection_compare",
        "compared": len(records),
        "threshold": distance_limit,
        "images": records,
        "matches": matches,
        "exact_match_count": sum(match["type"] == "exact" for match in matches),
        "visual_match_count": sum(match["type"] == "visual" for match in matches),
        "privacy": "Сравнение выполнено локально; изображения не отправлялись сторонним сервисам.",
    }




def _analyze_image_forensics(raw: bytes) -> dict[str, Any]:
    """Generate bounded forensic indicators and a small ELA preview."""
    from PIL import ImageFilter
    with Image.open(io.BytesIO(raw)) as source:
        source.seek(0)
        image = source.convert("RGB")
        width, height = image.size
        if width * height > MAX_IMAGE_PIXELS:
            raise ValueError("Превышен лимит 40 мегапикселей.")
        image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
        channel_stats, histograms = {}, {}
        for name, channel in zip(("red", "green", "blue"), image.split()):
            extrema, hist = channel.getextrema(), channel.histogram()
            bins = [sum(hist[i * 16:(i + 1) * 16]) for i in range(16)]
            histograms[name] = [round(v * 100 / max(1, sum(bins)), 2) for v in bins]
            count = max(1, sum(hist))
            mean = sum(i * v for i, v in enumerate(hist)) / count
            variance = sum(((i - mean) ** 2) * v for i, v in enumerate(hist)) / count
            channel_stats[name] = {"min": int(extrema[0]), "max": int(extrema[1]), "mean": round(mean, 2), "stddev": round(math.sqrt(variance), 2)}
        gray = image.convert("L")
        residual = ImageChops.difference(gray, gray.filter(ImageFilter.GaussianBlur(radius=2)))
        residual_extrema, residual_hist = residual.getextrema(), residual.histogram()
        residual_mean = sum(i * v for i, v in enumerate(residual_hist)) / max(1, sum(residual_hist))
        image_format, ela_preview, ela_stats = str(source.format or "").upper(), None, None
        if image_format in {"JPEG", "JPG"}:
            recompressed = io.BytesIO()
            image.save(recompressed, format="JPEG", quality=90, optimize=False)
            recompressed.seek(0)
            with Image.open(recompressed) as jpeg:
                diff = ImageChops.difference(image, jpeg.convert("RGB"))
            extrema = diff.getextrema()
            max_diff = max(c[1] for c in extrema) or 1
            scale = min(20.0, 255.0 / max_diff)
            ela = diff.point(lambda value: min(255, int(value * scale)))
            ela.thumbnail((640, 640), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            ela.save(output, format="PNG", optimize=True)
            ela_preview = "data:image/png;base64," + base64.b64encode(output.getvalue()).decode("ascii")
            dh = diff.convert("L").histogram()
            ela_stats = {"method": "JPEG re-save quality 90; amplified absolute difference",
                "max_channel_difference": int(max(c[1] for c in extrema)),
                "mean_difference": round(sum(i * v for i, v in enumerate(dh)) / max(1, sum(dh)), 3),
                "amplification": round(scale, 2)}
    return {"success": True, "mode": "image_forensics",
        "image": {"format": image_format, "width": width, "height": height},
        "channels": channel_stats, "histograms": histograms,
        "high_frequency_residual": {"method": "absolute difference from Gaussian blur radius 2",
            "mean": round(residual_mean, 3), "range": [int(residual_extrema[0]), int(residual_extrema[1])]},
        "ela": {"available": ela_preview is not None, "stats": ela_stats, "preview": ela_preview},
        "hex": {"bytes_analyzed": min(len(raw), 256), "total_bytes": len(raw), "preview": raw[:256].hex(" ")},
        "interpretation": "ELA и шумовые показатели — эвристические индикаторы. Они зависят от формата, повторного сжатия и содержимого и сами по себе не доказывают монтаж."}




def _analyze_lsb_stego(raw: bytes) -> dict[str, Any]:
    """Analyze RGB least-significant bits using bounded, dependency-free heuristics."""
    try:
        with Image.open(io.BytesIO(raw)) as source:
            width, height = source.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Превышен лимит 40 мегапикселей.")
            image = source.convert("RGB")
            image.thumbnail((768, 768), Image.Resampling.LANCZOS)
            pixels = list(image.getdata())
            out_pixels = []
            ones = 0
            bit_count = 0
            preview_bits = bytearray()
            byte_value = 0
            byte_bits = 0
            channel_hist = [[0] * 256 for _ in range(3)]
            for pixel in pixels:
                out_rgb = []
                for channel_index, value in enumerate(pixel):
                    channel_hist[channel_index][value] += 1
                    bit = value & 1
                    ones += bit
                    bit_count += 1
                    out_rgb.append(255 if bit else 0)
                    byte_value = (byte_value << 1) | bit
                    byte_bits += 1
                    if byte_bits == 8:
                        if len(preview_bits) < 512:
                            preview_bits.append(byte_value)
                        byte_value = 0
                        byte_bits = 0
                out_pixels.append(tuple(out_rgb))

            ratio = ones / max(1, bit_count)
            p0, p1 = 1.0 - ratio, ratio
            entropy = 0.0
            for probability in (p0, p1):
                if probability > 0:
                    entropy -= probability * math.log2(probability)

            chi_scores = []
            for hist in channel_hist:
                score = 0.0
                for even in range(0, 256, 2):
                    pair_total = hist[even] + hist[even + 1]
                    if pair_total < 8:
                        continue
                    expected = pair_total / 2.0
                    score += ((hist[even] - expected) ** 2 + (hist[even + 1] - expected) ** 2) / expected
                chi_scores.append(score / 128.0)

            preview_text = bytes(preview_bits).decode("utf-8", errors="ignore")
            preview_text = "".join(ch if ch.isprintable() or ch in "\n\r\t" else "." for ch in preview_text)
            preview_text = preview_text.strip()[:240]
            vis = Image.new("RGB", image.size)
            vis.putdata(out_pixels)
            buffer = io.BytesIO()
            vis.save(buffer, format="PNG", optimize=True)
            visual_b64 = base64.b64encode(buffer.getvalue()).decode("ascii")

        chi_mean = sum(chi_scores) / len(chi_scores)
        return {
            "success": True,
            "mode": "lsb_steganography_heuristic",
            "image": {"width": width, "height": height, "analyzed_width": image.width, "analyzed_height": image.height},
            "lsb": {
                "entropy": round(entropy, 4),
                "ones_ratio": round(ratio, 4),
                "chi_square_pair_score": round(chi_mean, 4),
                "channel_scores": [round(value, 4) for value in chi_scores],
                "visualization": "data:image/png;base64," + visual_b64,
                "text_preview": preview_text or None,
            },
            "interpretation": "Статистика LSB — только эвристика. Высокая энтропия или χ² не доказывают наличие скрытого сообщения; JPEG обычно разрушает LSB-данные.",
            "privacy": "Анализ выполнен локально на сервере панели; внешние сервисы не вызываются.",
        }
    except Exception as exc:
        return {"success": False, "error": f"Не удалось выполнить LSB-анализ: {exc}"}


class ToolPhotoSearch(ToolBase):
    @property
    def tool_id(self) -> str:
        return "photo-search"

    @property
    def name(self) -> str:
        return "Поиск по фотографии"

    @property
    def description(self) -> str:
        return "Загрузка фото: Pillow + опционально ExifTool (модуль tools/exif_inspector), хэши, reverse image search."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            if "compare_images" in params:
                return _compare_image_collection(params.get("compare_images"), params.get("threshold", 10))
            b64 = _strip_data_url(str(params.get("image_base64") or ""))
            if not b64:
                return {"success": False, "error": "Загрузите изображение (image_base64)."}
            # Проверяем размер закодированных данных до выделения памяти под декодированный файл.
            if len(b64) > ((MAX_IMAGE_BYTES + 2) // 3) * 4 + 8:
                return {"success": False, "error": "Файл слишком большой (лимит 12 MB)."}
            try:
                raw = base64.b64decode(b64, validate=True)
            except (ValueError, base64.binascii.Error):
                return {"success": False, "error": "Некорректные данные Base64."}
            if not raw:
                return {"success": False, "error": "Файл пустой."}
            if len(raw) > MAX_IMAGE_BYTES:
                return {"success": False, "error": "Файл слишком большой (лимит 12 MB)."}
            if params.get("stego") is True:
                return _analyze_lsb_stego(raw)
            if params.get("forensics") is True:
                if not _mime_from_magic(raw).startswith("image/"):
                    return {"success": False, "error": "Формат изображения не распознан."}
                try:
                    return _analyze_image_forensics(raw)
                except Exception as exc:
                    return {"success": False, "error": f"Не удалось выполнить форензик-анализ: {exc}"}

            filename = str(params.get("filename") or "").strip()[:255] or None
            mime_magic = _mime_from_magic(raw)
            if not mime_magic.startswith("image/"):
                return {"success": False, "error": "Формат файла не поддерживается или сигнатура изображения не распознана."}
            h = _hashes(raw)
            crc = _crc32_hex(raw)
            entropy = _shannon_entropy(raw)

            with Image.open(io.BytesIO(raw)) as img:
                w, hh = img.size
                if w <= 0 or hh <= 0 or (w * hh) > MAX_IMAGE_PIXELS:
                    return {
                        "success": False,
                        "error": "Слишком большое разрешение изображения (лимит 40 мегапикселей).",
                    }
                img.load()
                fmt = (img.format or "").upper()
                mode = img.mode

                try:
                    exif_raw = img.getexif()
                except Exception:
                    exif_raw = None

                exif = _exif_dict(img)
                gps = _gps_from_exif(exif_raw)
                summary = _exif_summary(exif) if isinstance(exif, dict) else {}

                phash = {
                    "ahash": _ahash(img, 8),
                    "dhash": _dhash(img, 8),
                }
                img_for_hash = img.copy()
                extra = _collect_extra_meta(img, raw)

            meta: dict[str, Any] = {
                "filename": filename,
                "format": fmt,
                "mime_detected": mime_magic,
                "width": w,
                "height": hh,
                "mode": mode,
                "bytes": len(raw),
                "header_hex": raw[:64].hex() if raw else "",
                **extra,
            }

            out: dict[str, Any] = {
                "success": True,
                "meta": meta,
                "hashes": {**h, "crc32": crc},
                "file_stats": {
                    "entropy_bits_per_byte": entropy,
                    "hint": "Очень высокая энтропия может указывать на шифрование/случайные данные; низкая — на сильное сжатие или простые паттерны.",
                },
                "perceptual": {**phash, "phash": _phash(img_for_hash, 8)},
                "exif": exif,
                "exif_summary": summary,
                "gps": gps,
            }

            try:
                out["exiftool"] = _run_exif_inspector_module(raw, filename, params)
            except Exception as ex:
                out["exiftool"] = {"ok": False, "error": str(ex)}

            img_for_hash.close()
            return out
        except Exception as e:
            return {"success": False, "error": str(e)}
