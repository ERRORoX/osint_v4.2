"""Делит большой текст на отдельные блоки-записи."""
from __future__ import annotations
import re
from modules.parser.extract_phones import extract_phones

def split_blocks(raw_text: str) -> list[str]:
    if not raw_text or not raw_text.strip():
        return []

    separators = [r"\n-{3,}\n", r"\n={3,}\n", r"\n#{2,}\n", r"\n\*{3,}\n"]
    blocks = [raw_text.strip()]
    
    for sep in separators:
        new_blocks = []
        for block in blocks:
            parts = re.split(sep, block)
            new_blocks.extend(p.strip() for p in parts if p.strip())
        blocks = new_blocks

    final = []
    for block in blocks:
        parts = re.split(r"\n\n+", block)
        final.extend(p.strip() for p in parts if p.strip())

    merged = []
    for block in final:
        lines = block.split("\n")
        sub_blocks = []
        current = []
        for line in lines:
            # Обнаружение телефона изолирует блок
            if extract_phones(line) and current:
                sub_blocks.append("\n".join(current))
                current = [line]
            else:
                current.append(line)
        if current:
            sub_blocks.append("\n".join(current))
        merged.extend(sub_blocks)

    result = []
    for block in merged:
        if extract_phones(block) or not result:
            result.append(block)
        else:
            result[-1] = result[-1] + "\n" + block
            
    return result if result else [raw_text.strip()]
