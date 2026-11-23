"""Вычисляет возраст от даты рождения (YYYY-MM-DD)."""
from __future__ import annotations
from datetime import datetime
from typing import Optional

def calculate_age(birth_date: Optional[str]) -> Optional[int]:
    if not birth_date:
        return None
    try:
        birth = datetime.strptime(birth_date, "%Y-%m-%d")
        today = datetime.now()
        age = today.year - birth.year
        if (today.month, today.day) < (birth.month, birth.day):
            age -= 1
        return age
    except (ValueError, TypeError):
        return None
