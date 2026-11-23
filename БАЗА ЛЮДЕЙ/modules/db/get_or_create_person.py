"""Находит контакт по телефону или создаёт нового."""
from __future__ import annotations
from typing import Optional
from modules.db.find_person_by_phone import find_person_by_phone
from modules.db.get_connection import get_connection
from modules.db.normalize_phone import normalize_phone

def get_or_create_person(phone: str, name: Optional[str] = None) -> int:
    norm = normalize_phone(phone)
    existing = find_person_by_phone(norm)
    
    # Очищаем входящее имя от лишних пробелов
    clean_name = name.strip() if name else None
    
    with get_connection() as conn:
        if existing:
            if clean_name:
                row = conn.execute("SELECT name FROM people WHERE id = ?", (existing,)).fetchone()
                # Обновляем имя, если его не было ИЛИ если новое имя более длинное/полное
                current_name = row["name"] if row else None
                if not current_name or (len(clean_name) > len(current_name)):
                    conn.execute(
                        "UPDATE people SET name = ?, updated_at = datetime('now','localtime') WHERE id = ?",
                        (clean_name, existing),
                    )
            return existing
            
        cur = conn.execute("INSERT INTO people (phone, name) VALUES (?, ?)", (norm, clean_name))
        return cur.lastrowid
