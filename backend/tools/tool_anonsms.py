"""
Инструмент ANONSMS: отправка SMS через textbelt API.
Бесплатный ключ "textbelt" — лимит 1 SMS в день. Свой ключ (textbelt.com/create-key) — больше квоты.
"""
from .base import ToolBase
import os
import requests
from datetime import datetime, timezone, timedelta
from typing import Any


_GSM7_BASIC = set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà")
_GSM7_EXT = set("^{}\\\\[~]|€")


def _message_units(message: str) -> tuple[str, int, int]:
    """Return encoding, encoded units and the single-SMS limit."""
    if all(char in _GSM7_BASIC or char in _GSM7_EXT for char in message):
        return "GSM-7", sum(2 if char in _GSM7_EXT else 1 for char in message), 160
    return "Unicode", sum(2 if ord(char) > 0xFFFF else 1 for char in message), 70


def _validate_phone(params: dict) -> str | None:
    """Validate an E.164 destination assembled from country and national number."""
    cc = (params.get("country_code") or "").strip().lstrip("+")
    pn = (params.get("phone_number") or "").strip()
    pn = "".join(char for char in pn if char.isdigit())
    if not cc.isdigit() or not (1 <= len(cc) <= 3):
        return "Некорректный код страны (1–3 цифры)."
    if not pn.isdigit() or not (4 <= len(pn) <= 14) or pn.startswith("0"):
        return "Некорректный национальный номер."
    if len(cc + pn) > 15:
        return "Международный номер превышает допустимую длину E.164 (15 цифр)."
    return None


class ToolAnonsms(ToolBase):
    @property
    def tool_id(self) -> str:
        return "anonsms"

    @property
    def name(self) -> str:
        return "Анонимные SMS"

    @property
    def description(self) -> str:
        return "Отправка SMS через Textbelt; данные отправителя определяются провайдером и операторами."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        err = _validate_phone(params)
        if err:
            return {"success": False, "error": err}
        message = params.get("message") or ""
        if not isinstance(message, str) or not message.strip():
            return {"success": False, "error": "Укажите текст сообщения.", "error_code": "empty_message"}
        encoding, units, limit = _message_units(message)
        if units > limit:
            return {
                "success": False,
                "error": f"Сообщение превышает лимит одного SMS: {units}/{limit} единиц ({encoding}).",
                "error_code": "message_too_long",
                "encoding": encoding,
                "units": units,
                "limit": limit,
            }

        country_code = "+" + (params.get("country_code") or "").strip().lstrip("+")
        phone_number = "".join(char for char in (params.get("phone_number") or "") if char.isdigit())
        phone = country_code + phone_number
        # Свой ключ с textbelt.com/create-key даёт больше SMS; иначе бесплатный лимит (1/день)
        api_key = (params.get("api_key") or "").strip() or os.environ.get("TEXTBELT_API_KEY") or "textbelt"

        try:
            resp = requests.post(
                "https://textbelt.com/text",
                json={"phone": phone, "message": message, "key": api_key},
                timeout=(8, 30),
            )
            try:
                data = resp.json()
            except ValueError:
                data = {"error": (resp.text or f"HTTP {resp.status_code}")[:500]}
            if not isinstance(data, dict):
                data = {"error": "Textbelt вернул ответ неожиданного формата."}
            service_error = str(data.get("error") or resp.text or f"HTTP {resp.status_code}")
            normalized_error = service_error.casefold()

            # Textbelt может вернуть ограничение направления в JSON даже при HTTP 200.
            country_free_disabled = (
                "free sms are disabled for this country" in normalized_error
                or ("free sms" in normalized_error and "country" in normalized_error and "abuse" in normalized_error)
            )
            if country_free_disabled:
                return {
                    "success": False,
                    "error": service_error,
                    "error_code": "country_free_sms_disabled",
                    "error_category": "country_restriction",
                    "user_message": (
                        "Textbelt отключил бесплатную отправку SMS для этой страны "
                        "из-за злоупотреблений. Это ограничение бесплатного режима, "
                        "а не ошибка номера или OSINT Panel. Возможность платной отправки "
                        "нужно проверять отдельно для вашего API-ключа."
                    ),
                    "raw": data,
                }

            if resp.status_code != 200 or data.get("success") is False:
                code = "textbelt_rejected"
                category = "provider_rejection"
                user_message = "Textbelt отклонил запрос. Проверьте номер, ключ и условия отправки."
                if "quota" in normalized_error or "limit" in normalized_error:
                    code = "provider_quota_exhausted"
                    category = "quota"
                    user_message = "Квота API-ключа Textbelt исчерпана или недоступна. Проверьте баланс и лимиты ключа."
                elif "invalid" in normalized_error and ("phone" in normalized_error or "number" in normalized_error):
                    code = "invalid_phone"
                    category = "invalid_destination"
                    user_message = "Textbelt отклонил номер. Проверьте международный формат и код страны."
                elif "invalid" in normalized_error and "key" in normalized_error:
                    code = "invalid_api_key"
                    category = "credentials"
                    user_message = "Textbelt не принял API-ключ. Проверьте его в настройках панели."
                return {
                    "success": False,
                    "error": service_error,
                    "error_code": code,
                    "error_category": category,
                    "user_message": user_message,
                    "raw": data,
                }
            # Реальный лимит: бесплатный ключ — 1 SMS в 24 часа; платный — по квоте
            quota = data.get("quotaRemaining")
            if api_key != "textbelt":
                # A paid key is governed by the provider's account quota, not our free-key cooldown.
                next_sms_at = None
            elif quota is not None and quota > 0:
                next_sms_at = None
            else:
                next_sms_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
            data["nextSmsAt"] = next_sms_at
            return {"success": True, "response": data}
        except requests.exceptions.ReadTimeout as e:
            return {
                "success": False,
                "error": str(e) or "Textbelt не вернул ответ вовремя.",
                "error_code": "delivery_result_unknown",
                "error_category": "timeout_unknown",
                "user_message": (
                    "Textbelt не успел вернуть ответ. Запрос мог быть обработан, "
                    "поэтому результат отправки неизвестен. Не отправляйте сообщение повторно, "
                    "пока не проверите историю или статус у провайдера."
                ),
            }
        except requests.exceptions.ConnectTimeout as e:
            return {
                "success": False,
                "error": str(e) or "Не удалось установить соединение с Textbelt.",
                "error_code": "provider_connection_timeout",
                "error_category": "connection_error",
                "user_message": "Не удалось установить соединение с Textbelt. SMS, вероятно, не была передана провайдеру.",
            }
        except requests.exceptions.RequestException as e:
            return {
                "success": False,
                "error": str(e),
                "error_code": "provider_network_error",
                "error_category": "network_error",
                "user_message": "Ошибка сетевого соединения с Textbelt. Проверьте подключение и доступность сервиса.",
            }
