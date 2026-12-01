"""Privacy-preserving phone number metadata lookup using libphonenumber."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse, quote
from base64 import b64encode
import json
import os
import time
from urllib.request import Request, urlopen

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
    """Search only indexed public pages. Name matches are leads, never identity proof."""
    brave_key = os.environ.get("BRAVE_SEARCH_API_KEY", "").strip()
    google_key = os.environ.get("GOOGLE_CSE_API_KEY", "").strip()
    engine_id = os.environ.get("GOOGLE_CSE_CX", "").strip()
    variants = _person_name_variants(name)
    if brave_key:
        provider, provider_key = "Brave Search", brave_key
    elif google_key and engine_id:
        provider, provider_key = "Google Custom Search", google_key
    else:
        return {"configured": False, "status": "not_configured", "provider": None,
                "message": "Локальный поиск работает. Для автоматического поиска публичных страниц OK.ru и других сайтов настройте BRAVE_SEARCH_API_KEY либо GOOGLE_CSE_API_KEY вместе с GOOGLE_CSE_CX.",
                "services": [], "results": [], "variants": variants,
                "platform_results": {"ok_ru": []},
                "privacy_note": "Без подключённого поискового провайдера выдача внешних сайтов недоступна; закрытые профили не проверяются."}

    # Используем только введённые пользователем имя/ФИО и, если указано, город/страну.
    quoted = lambda value: '"' + value.replace('"', " ").strip() + '"'
    base_name = quoted(variants[0])
    location_term = f" {quoted(location)}" if location else ""
    primary_query = base_name + location_term
    alternative_name = quoted(variants[1]) if len(variants) > 1 else base_name
    queries = [
        ("Весь публичный веб · точное совпадение", primary_query),
        ("Весь публичный веб · альтернативное написание", alternative_name + location_term),
        ("Одноклассники · публичные страницы", f"site:ok.ru {primary_query}"),
        ("ВКонтакте · публичные страницы", f"site:vk.com {primary_query}"),
        ("Telegram · публичные страницы", f"site:t.me {primary_query}"),
        ("Facebook · публичные страницы", f"site:facebook.com {primary_query}"),
        ("Instagram · публичные страницы", f"site:instagram.com {primary_query}"),
        ("LinkedIn · публичные страницы", f"site:linkedin.com {primary_query}"),
        ("TikTok · публичные страницы", f"site:tiktok.com {primary_query}"),
        ("YouTube · публичные страницы", f"site:youtube.com {primary_query}"),
        ("GitHub · публичные страницы", f"site:github.com {primary_query}"),
        ("Публичные документы · точное имя", f"{primary_query} filetype:pdf"),
    ]
    for variant in variants[1:]:
        queries.append(("Одноклассники · альтернативное написание", f"site:ok.ru {quoted(variant)}{location_term}"))
    for variant in variants[2:4]:
        queries.append(("Дополнительное написание · публичный веб", quoted(variant) + location_term))

    services, results, seen = [], [], set()
    service_results = {}
    interval, last_request = 1.0, 0.0
    retrieved_at = datetime.now(timezone.utc).isoformat()
    for label, query in queries:
        service_start = len(results)
        try:
            if provider == "Brave Search":
                now = time.monotonic()
                if last_request:
                    time.sleep(max(0.0, interval - (now - last_request)))
                last_request = time.monotonic()
                request = Request(
                    "https://api.search.brave.com/res/v1/web/search?" + urlencode({"q": query, "count": 20, "safesearch": "moderate"}),
                    headers={"Accept": "application/json", "X-Subscription-Token": provider_key,
                             "User-Agent": "OSINT-Panel-PersonSearch/3.0"},
                )
                with urlopen(request, timeout=15) as response:
                    payload = json.loads(response.read(1_000_000).decode("utf-8"))
                items = (payload.get("web") or {}).get("results") or []
            else:
                request = Request(
                    "https://www.googleapis.com/customsearch/v1?" + urlencode({"key": provider_key, "cx": engine_id, "q": query, "num": 10}),
                    headers={"Accept": "application/json", "User-Agent": "OSINT-Panel-PersonSearch/3.0"},
                )
                with urlopen(request, timeout=15) as response:
                    payload = json.loads(response.read(1_000_000).decode("utf-8"))
                items = payload.get("items") or []
            count = 0
            for item in items[:20]:
                link = str(item.get("url") or item.get("link") or "").strip()
                if not link.startswith(("https://", "http://")) or link in seen:
                    continue
                seen.add(link)
                results.append({
                    "title": str(item.get("title") or "Публичная страница")[:240],
                    "url": link[:2000], "domain": (urlparse(link).hostname or "").lower()[:180],
                    "snippet": str(item.get("description") or item.get("snippet") or "")[:600],
                    "source": label, "query": query[:500], "retrieved_at": retrieved_at,
                    "match_type": "совпадение по ФИО; личность не подтверждена",
                    "confidence": "низкая",
                    "confidence_reason": "Поисковое совпадение по имени не подтверждает принадлежность страницы искомому человеку.",
                })
                count += 1
            services.append({"name": label, "status": "found" if count else "no_public_results", "count": count})
            service_results[label] = results[service_start:]
        except Exception as exc:
            code = getattr(exc, "code", None)
            services.append({"name": label, "status": "error", "count": 0,
                             "message": f"HTTP {code}" if isinstance(code, int) else type(exc).__name__})
            service_results[label] = []
    successful = sum(item["status"] != "error" for item in services)
    return {
        "configured": True, "status": "completed" if successful else "provider_error",
        "provider": provider, "provider_label": provider, "retrieved_at": retrieved_at,
        "message": f"Поиск завершён: {len(results)} уникальных публичных страниц по {len(queries)} направлениям. Совпадения требуют ручной проверки.",
        "variants": variants, "services": services, "results": results[:500],
        "platform_results": {"ok_ru": service_results.get("Одноклассники · публичные страницы", [])},
        "privacy_note": "Проверяются только публично индексируемые страницы. Закрытые профили, приватные контакты и сырые дампы утечек не проверяются.",
    }

def _twilio_lookup(e164: str) -> dict[str, Any]:
    """Optional, explicit opt-in lookup via the official Twilio Lookup API."""
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    if not account_sid or not auth_token:
        return {
            "status": "not_configured",
            "provider": "Twilio Lookup",
            "message": "Twilio API не настроен. Добавьте TWILIO_ACCOUNT_SID и TWILIO_AUTH_TOKEN в локальный .env.",
        }
    url = "https://lookups.twilio.com/v2/PhoneNumbers/" + quote(e164, safe="") + "?" + urlencode({"Fields": "line_type_intelligence"})
    credentials = b64encode(f"{account_sid}:{auth_token}".encode("utf-8")).decode("ascii")
    request = Request(url, headers={
        "Accept": "application/json",
        "Authorization": "Basic " + credentials,
        "User-Agent": "OSINT-Panel-Phone/2.9",
    })
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.loads(response.read(250_000).decode("utf-8"))
        intelligence = payload.get("line_type_intelligence") or {}
        return {
            "status": "completed",
            "provider": "Twilio Lookup",
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "line_type": intelligence.get("type") or "Не определён",
            "carrier": intelligence.get("carrier_name") or "Нет сведений",
            "mobile_country_code": intelligence.get("mobile_country_code"),
            "mobile_network_code": intelligence.get("mobile_network_code"),
            "message": "Получены технические метаданные линии. Они не устанавливают личность владельца.",
            "privacy_note": "Номер был передан Twilio по вашему явному выбору.",
        }
    except Exception as exc:
        code = getattr(exc, "code", None)
        return {
            "status": "error",
            "provider": "Twilio Lookup",
            "message": f"Запрос Twilio не выполнен (HTTP {code})." if isinstance(code, int) else f"Запрос Twilio не выполнен: {type(exc).__name__}.",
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
        external_lookup = _twilio_lookup(e164) if params.get("external_lookup") is True else {
            "status": "not_requested",
            "provider": "Twilio Lookup",
            "message": "Внешний запрос не выполнялся. Для передачи номера включите соответствующий флажок.",
        }
        report = {"success": True, "output": "\n".join(lines), "metadata": metadata,
                  "external_lookup": external_lookup}
        return report


__all__ = ["ToolPhoneLookup"]
