"""Удаляет соцпрофиль."""
from __future__ import annotations

from modules.db.get_connection import get_connection


def delete_social_profile(social_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM social_profiles WHERE id = ?", (social_id,))
