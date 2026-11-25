#!/usr/bin/env python3
"""Одноразовое исправление EXIF Orientation в уже сохранённых фотографиях.

По умолчанию работает в режиме предварительного просмотра. Для записи изменений
добавьте --apply. Перед изменением каждого файла создаётся резервная копия.
"""
from __future__ import annotations

import argparse
import os
import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}


def corrected_bytes(path: Path) -> bytes | None:
    """Return corrected image bytes, or None if EXIF rotation is not required."""
    with Image.open(path) as image:
        orientation = image.getexif().get(274)
        if not orientation or int(orientation) == 1:
            return None

        corrected = ImageOps.exif_transpose(image)
        output = BytesIO()
        options = {}
        if image.info.get("icc_profile"):
            options["icc_profile"] = image.info["icc_profile"]
        if image.info.get("dpi"):
            options["dpi"] = image.info["dpi"]
        image_format = image.format or path.suffix.lstrip(".").upper()
        if image_format in {"JPG", "JPEG"}:
            if corrected.mode not in {"RGB", "L"}:
                corrected = corrected.convert("RGB")
            options.update({"quality": 95, "optimize": True})
        exif = corrected.getexif()
        if exif:
            options["exif"] = exif.tobytes()
        corrected.save(output, format=image_format, **options)
        return output.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    default_uploads = Path(__file__).resolve().parents[1] / "data" / "uploads"
    parser.add_argument("--uploads-dir", type=Path, default=default_uploads,
                        help="папка uploads (по умолчанию: БАЗА ЛЮДЕЙ/data/uploads)")
    parser.add_argument("--apply", action="store_true",
                        help="сохранить исправленные изображения; без флага только показать список")
    parser.add_argument("--no-backup", action="store_true",
                        help="не создавать резервные копии (не рекомендуется)")
    args = parser.parse_args()

    uploads = args.uploads_dir.expanduser().resolve()
    folders = [uploads / "photos", uploads / "avatars"]
    candidates = [file for folder in folders if folder.is_dir()
                  for file in folder.rglob("*")
                  if file.is_file() and file.suffix.lower() in IMAGE_EXTENSIONS]

    changed = 0
    failed = 0
    backup_root = uploads / ".exif-orientation-backups"

    print("Режим:", "ИЗМЕНЕНИЕ" if args.apply else "ПРЕДПРОСМОТР")
    print("Папка:", uploads)
    for path in candidates:
        try:
            data = corrected_bytes(path)
            if data is None:
                continue
            changed += 1
            print(("ИСПРАВИТЬ: " if args.apply else "НАЙДЕН EXIF: ") + str(path))
            if not args.apply:
                continue

            if not args.no_backup:
                relative = path.relative_to(uploads)
                backup = backup_root / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                if not backup.exists():
                    shutil.copy2(path, backup)

            fd, temp_name = tempfile.mkstemp(prefix=path.stem + ".", suffix=path.suffix, dir=path.parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                os.replace(temp_name, path)
            finally:
                if os.path.exists(temp_name):
                    os.unlink(temp_name)
        except Exception as error:
            failed += 1
            print("ОШИБКА:", path, "-", error)

    print(f"Файлов с EXIF-поворотом: {changed}; ошибок: {failed}")
    if not args.apply:
        print("Ничего не изменено. Для исправления запустите скрипт с параметром --apply.")
    elif not args.no_backup and changed:
        print("Резервные копии:", backup_root)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
