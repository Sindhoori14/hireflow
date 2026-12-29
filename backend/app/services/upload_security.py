"""Additional hardening utilities for uploaded files."""

import re

NULL_BYTE = "\x00"


def has_safe_filename(filename: str) -> bool:
    if not filename or NULL_BYTE in filename:
        return False
    if ".." in filename or "/" in filename or "\\" in filename:
        return False
    return bool(re.match(r"^[A-Za-z0-9._ -]+$", filename))


def is_suspicious_archive(data: bytes) -> bool:
    """Reject ZIP archives containing suspicious macro/executable markers."""
    lowered = data.lower()
    for marker in (b"vbaproject.bin", b".exe", b".bat", b".ps1"):
        if marker in lowered:
            return True
    return False
