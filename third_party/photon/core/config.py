# Local OSINT Panel integration changes by ERRORoX, 2026-12-06. See ../INTEGRATION.md.
"""Configuration options for Photon."""

VERBOSE = False

INTELS = [
    'facebook.com',
    'github.com',
    'instagram.com',
    'youtube.com',
]

BAD_TYPES = (
    'bmp',
    'css',
    'csv',
    'docx',
    'ico',
    'jpeg',
    'jpg',
    'js',
    'json',
    'pdf',
    'png',
    'svg',
    'xls',
    'xml',
)

# Paths explicitly disallowed by the target site's robots.txt.
DISALLOWED_PATHS = set()
