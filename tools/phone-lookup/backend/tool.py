"""Privacy-preserving phone number metadata lookup using libphonenumber."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
from urllib.parse import quote
import os
import shutil
import subprocess
import tempfile

from tools.base import ToolBase


def _person_name_variants(name: str) -> list[str]:
    """Generate conservative Cyrillic/Latin variants locally."""
    translit = {"а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"yo","ж":"zh","з":"z","и":"i","й":"y","к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t","у":"u","ф":"f","х":"kh","ц":"ts","ч":"ch","ш":"sh","щ":"shch","ъ":"","ы":"y","ь":"","э":"e","ю":"yu","я":"ya","ғ":"gh","ӣ":"i","қ":"q","ӯ":"u","ҳ":"h","ҷ":"j"}
    def latin(value: str) -> str:
        return "".join(translit.get(char, char) for char in value.lower())
    words = name.split()
    candidates = [name, latin(name)]
    if len(words) >= 2:
        reversed_name = " ".join(reversed(words))
        candidates.extend([reversed_name, latin(reversed_name)])
    if len(words) == 3:
        reordered = " ".join((words[0], words[2], words[1]))
        candidates.extend([reordered, latin(reordered)])
    result, seen = [], set()
    for item in candidates:
        cleaned = " ".join(item.split()).strip()
        if cleaned and cleaned.casefold() not in seen:
            seen.add(cleaned.casefold())
            result.append(cleaned)
    return result[:6]


def _search_public_person(name: str, location: str = "") -> dict[str, Any]:
    """Prepare free public-web search links; never calls paid search APIs."""
    variants = _person_name_variants(name)
    quoted = lambda value: '"' + value.replace('"', ' ').strip() + '"'
    location_term = f" {quoted(location)}" if location else ""
    query = quoted(variants[0]) + location_term
    engines = [
        ("Google", "https://www.google.com/search?q="),
        ("Bing", "https://www.bing.com/search?q="),
        ("DuckDuckGo", "https://duckduckgo.com/?q="),
        ("Yandex", "https://yandex.com/search/?text="),
    ]
    search_links = []
    for variant in variants:
        variant_query = quoted(variant) + location_term
        for engine, base in engines:
            search_links.append({
                "name": engine + " · " + variant,
                "url": base + quote(variant_query),
                "query": variant_query,
            })
    platform_queries = [
        ("Одноклассники · OK.ru", "site:ok.ru"),
        ("ВКонтакте", "site:vk.com"),
        ("Telegram", "site:t.me"),
        ("Instagram", "site:instagram.com"),
        ("Публичные документы", "filetype:pdf"),
    ]
    for label, operator in platform_queries:
        for variant in variants[:4]:
            platform_query = f"{operator} {quoted(variant)}{location_term}"
            search_links.append({
                "name": label + " · " + variant,
                "url": "https://www.google.com/search?q=" + quote(platform_query),
                "query": platform_query,
            })
    return {
        "configured": True,
        "status": "manual_search_ready",
        "provider": "Бесплатные поисковые системы · ручной переход",
        "provider_label": "Бесплатный публичный поиск",
        "message": "Подготовлены бесплатные ссылки на публичные поисковые системы. Результаты открываются в браузере; автоматический сбор и платные API не используются.",
        "variants": variants,
        "services": [],
        "search_links": search_links,
        "results": [],
        "platform_results": {"ok_ru": []},
        "privacy_note": "Запрос выполняется только после открытия ссылки пользователем в выбранной поисковой системе. Закрытые профили и приватные данные не проверяются.",
    }


def _run_phoneinfoga(e164: str) -> dict[str, Any]:
    """Run the optional open-source scanner only after explicit user opt-in.

    The scanner receives a minimal environment and an empty temporary working
    directory so it cannot load the OSINT Panel .env or paid API credentials.
    """
    executable = shutil.which("phoneinfoga")
    if not executable:
        return {
            "status": "not_installed",
            "provider": "PhoneInfoga",
            "message": "PhoneInfoga не установлен. Установите бесплатный CLI отдельно; автоматическая установка не выполняется.",
            "install_url": "https://github.com/sundowndev/phoneinfoga",
        }
    safe_env = {
        "PATH": os.environ.get("PATH", ""),
        "NO_COLOR": "1",
        "TERM": "dumb",
    }
    try:
        with tempfile.TemporaryDirectory(prefix="osint-phoneinfoga-") as workdir:
            completed = subprocess.run(
                [executable, "scan", "-n", e164],
                cwd=workdir,
                env=safe_env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=45,
                check=False,
            )
        output = ((completed.stdout or "") + (completed.stderr or "")).strip()
        output = output[:12000]
        return {
            "status": "completed" if completed.returncode == 0 else "error",
            "provider": "PhoneInfoga",
            "return_code": completed.returncode,
            "output": output,
            "message": "Сканирование завершено. Вывод содержит только результаты доступных сканеров и требует ручной проверки."
            if completed.returncode == 0 else "PhoneInfoga завершился с ошибкой. Проверьте вывод и установку инструмента.",
            "privacy_note": "Номер передан внешним публичным сканерам. API-ключи и .env OSINT Panel не передавались.",
        }
    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "provider": "PhoneInfoga",
            "message": "PhoneInfoga не завершил проверку за 45 секунд. Запрос остановлен.",
        }
    except OSError as exc:
        return {
            "status": "error",
            "provider": "PhoneInfoga",
            "message": "Не удалось запустить PhoneInfoga: " + type(exc).__name__,
        }


class ToolPhoneLookup(ToolBase):
    @property
    def tool_id(self) -> str:
        return "phone-lookup"

    @property
    def name(self) -> str:
        return "Phone"

    @property
    def description(self) -> str:
        return "Проверка формата и публичных технических метаданных международного номера."


    def search_person(self, name: str, location: str = "") -> dict[str, Any]:
        clean_name = " ".join(str(name or "").split())
        clean_location = " ".join(str(location or "").split())
        if len(clean_name) < 2 or len(clean_name) > 120:
            return {"success": False, "error": "Введите имя или ФИО (от 2 до 120 символов)."}
        if len(clean_location) > 100:
            return {"success": False, "error": "Слишком длинное название города или страны."}
        return {"success": True, "person_search": _search_public_person(clean_name, clean_location)}

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        raw = str(params.get("phone") or "").strip()
        if not raw or not raw.startswith("+"):
            return {"success": False, "error": "Введите номер в международном формате, начиная с + (например, +992...)."}
        if len(raw) > 40:
            return {"success": False, "error": "Слишком длинный ввод. Проверьте номер."}

        try:
            import phonenumbers
            from phonenumbers import (
                PhoneNumberFormat, PhoneNumberType, carrier, geocoder,
                number_type, timezone,
            )
        except ImportError:
            return {"success": False, "error": "Не установлена зависимость phonenumbers. Откройте Настройки → Проверить инструменты и установите её."}

        try:
            number = phonenumbers.parse(raw, None, keep_raw_input=True)
        except phonenumbers.NumberParseException:
            return {"success": False, "error": "Не удалось разобрать номер. Проверьте код страны и формат."}

        possible_reason = phonenumbers.is_possible_number_with_reason(number)
        reason_names = {
            phonenumbers.ValidationResult.IS_POSSIBLE: "Возможная длина",
            phonenumbers.ValidationResult.IS_POSSIBLE_LOCAL_ONLY: "Возможен только локальный формат",
            phonenumbers.ValidationResult.INVALID_COUNTRY_CODE: "Недопустимый код страны",
            phonenumbers.ValidationResult.TOO_SHORT: "Слишком короткий номер",
            phonenumbers.ValidationResult.TOO_LONG: "Слишком длинный номер",
            phonenumbers.ValidationResult.INVALID_LENGTH: "Недопустимая длина",
        }
        if possible_reason != phonenumbers.ValidationResult.IS_POSSIBLE:
            return {"success": False, "error": "Номер не соответствует ожидаемой длине: " + reason_names.get(possible_reason, "неизвестная причина") + "."}
        if not phonenumbers.is_valid_number(number):
            return {"success": False, "error": "Формат распознан, но номер не входит в известный действительный диапазон плана нумерации."}

        kind = number_type(number)
        type_names = {
            PhoneNumberType.FIXED_LINE: "Стационарный",
            PhoneNumberType.MOBILE: "Мобильный",
            PhoneNumberType.FIXED_LINE_OR_MOBILE: "Стационарный или мобильный",
            PhoneNumberType.TOLL_FREE: "Бесплатный",
            PhoneNumberType.PREMIUM_RATE: "Премиум-тариф",
            PhoneNumberType.SHARED_COST: "Совместная оплата",
            PhoneNumberType.VOIP: "VoIP",
            PhoneNumberType.PERSONAL_NUMBER: "Персональный номер",
            PhoneNumberType.PAGER: "Пейджер",
            PhoneNumberType.UAN: "Универсальный номер",
            PhoneNumberType.VOICEMAIL: "Голосовая почта",
            PhoneNumberType.UNKNOWN: "Не определён",
        }
        region = phonenumbers.region_code_for_number(number) or "Не определён"
        carrier_name = carrier.name_for_number(number, "ru") or carrier.name_for_number(number, "en") or "Нет сведений"
        e164 = phonenumbers.format_number(number, PhoneNumberFormat.E164)
        international = phonenumbers.format_number(number, PhoneNumberFormat.INTERNATIONAL)
        national = phonenumbers.format_number(number, PhoneNumberFormat.NATIONAL)
        country_name = geocoder.country_name_for_number(number, "ru") or geocoder.country_name_for_number(number, "en") or region
        geographic_description = geocoder.description_for_number(number, "ru") or geocoder.description_for_number(number, "en") or ""
        time_zones = list(timezone.time_zones_for_number(number))
        extension = getattr(number, "extension", "") or ""
        # This tool accepts only E.164 input beginning with '+', so the source
        # is known from the raw input. Avoid relying on non-portable enum fields
        # that are absent from some python-phonenumbers versions.
        country_code_source = "Международный номер с +"
        number_type_code = getattr(kind, "name", "UNKNOWN")
        metadata = {
            "e164": e164,
            "national_significant_number": str(number.national_number),
            "country_code_source": country_code_source,
            "number_type_code": number_type_code,
            "is_possible": True,
            "is_valid": True,
            "carrier_note": "Справка по исходному диапазону; перенос номера может изменить фактического оператора.",
            "geographic_note": "Справочная зона плана нумерации, не местоположение абонента.",
            "international": international,
            "national": national,
            "country_calling_code": number.country_code,
            "country_name": country_name,
            "region": region,
            "region_name": region,
            "geographic_description": geographic_description,
            "number_type": type_names.get(kind, "Не определён"),
            "carrier": carrier_name,
            "time_zones": time_zones,
            "extension": extension,
            "possible_reason": reason_names.get(possible_reason, "Возможная длина"),
            "valid": True,
            "source": "libphonenumber",
        }
        lines = [
            f"Номер: {international}",
            f"Формат E.164: {e164}",
            f"Национальный формат: {national}",
            f"Страна: {country_name}",
            f"Код страны: +{number.country_code}",
            f"Регион плана нумерации: {region}",
            f"Географическое описание: {geographic_description or 'Нет справочных данных'}",
            f"Тип номера: {metadata['number_type']} ({number_type_code})",
            f"Значащая часть национального номера: {number.national_number}",
            f"Источник кода страны: {country_code_source}",
            f"Оператор исходного диапазона: {carrier_name}",
            f"Часовые пояса: {', '.join(time_zones) or 'Нет сведений'}",
            "Валидность: соответствует известному плану нумерации",
            "",
            "Важно: это не проверка активности SIM-карты и не подтверждение владельца. Оператор может не учитывать перенос номера. Географическое описание — справочное, не текущее местоположение.",
            "Данные оператора и географии относятся к плану нумерации и не доказывают фактическое использование номера.",
            "Источник: локальная база метаданных libphonenumber.",
        ]
        phoneinfoga = _run_phoneinfoga(e164) if params.get("phoneinfoga") is True else {
            "status": "not_requested",
            "provider": "PhoneInfoga",
            "message": "Внешнее сканирование PhoneInfoga не запрашивалось.",
        }
        report = {"success": True, "output": "\n".join(lines), "metadata": metadata,
                  "phoneinfoga": phoneinfoga}
        return report


__all__ = ["ToolPhoneLookup"]
