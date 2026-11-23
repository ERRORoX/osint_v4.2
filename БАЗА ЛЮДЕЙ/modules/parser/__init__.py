"""
Модули разбора текста. Имя файла = имя функции.
"""
from modules.parser.extract_phones import extract_phones
from modules.parser.extract_date import extract_date
from modules.parser.extract_time import extract_time
from modules.parser.extract_email import extract_email
from modules.parser.extract_name import extract_name
from modules.parser.detect_category import detect_category
from modules.parser.clean_text import clean_text
from modules.parser.split_blocks import split_blocks
from modules.parser.parse_block import parse_block
from modules.parser.import_text import import_text
from modules.parser.parse_profile import parse_profile, is_structured_profile
from modules.parser.import_profile import import_profile

__all__ = [
    "extract_phones", "extract_date", "extract_time", "extract_email",
    "extract_name", "detect_category", "clean_text", "split_blocks",
    "parse_block", "import_text",
    "parse_profile", "is_structured_profile", "import_profile",
]
