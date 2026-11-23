"""Нормализует телефон: РФ → 7…, остальные международные коды сохраняет."""
from __future__ import annotations


def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
        
    digits = "".join(c for c in phone if c.isdigit())
    if not digits:
        return ""

    # РФ / СНГ стандарты
    if len(digits) == 11 and digits.startswith("8"):
        return "7" + digits[1:]
    if len(digits) == 10:
        return "7" + digits
    if len(digits) == 11 and digits.startswith("7"):
        return digits

    # Международные номера других стран (от 11 до 15 цифр)
    if 11 <= len(digits) <= 15:
        return digits

    # Если номер слишком короткий (меньше 7 цифр), это невалидный контакт
    if len(digits) < 7:
        return ""

    return digits
