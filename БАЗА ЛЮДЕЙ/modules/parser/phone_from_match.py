"""Достаёт нормализованный телефон из regex-совпадения."""
from __future__ import annotations

import re


def phone_from_match(m: re.Match) -> str:
    digits = "".join(g for g in m.groups() if g)
    if not digits:
        return ""
    if len(digits) == 10:
        return "7" + digits
    if len(digits) == 11 and digits.startswith("8"):
        return "7" + digits[1:]
    if len(digits) == 11 and digits.startswith("7"):
        return digits
    if 11 <= len(digits) <= 15:
        return digits
    return ""
