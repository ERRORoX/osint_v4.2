"""Conservative classification of public corporate relationship mentions."""
from __future__ import annotations
import re

_PATTERNS = {
    "supplier": (r"supplied by", r"supplier", r"manufacturer of", r"distributor for", r"предоставляет оборудование", r"поставщик"),
    "customer": (r"customer of", r"client of", r"purchased from", r"buyer", r"заказчик", r"покупатель", r"приобрела у"),
    "partner": (r"partner of", r"strategic partner", r"official partner", r"партн[её]р", r"представитель бренда", r"authorized distributor"),
}

def classify_relationship(text: str) -> tuple[str, list[str]]:
    normalized = str(text or "").casefold()
    matches = []
    for role, patterns in _PATTERNS.items():
        found = [pattern for pattern in patterns if re.search(pattern, normalized)]
        if found:
            matches.append((role, found))
    if len(matches) != 1:
        return "mention", ["ambiguous_or_no_relationship_language"]
    role, evidence = matches[0]
    return role, [f"matched:{pattern}" for pattern in evidence]
