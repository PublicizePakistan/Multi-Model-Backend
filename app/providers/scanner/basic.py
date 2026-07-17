"""
app/providers/scanner/basic.py
Basic file scanner for development.
In production replace with ClamAV or VirusTotal.
Checks file size, extension, and basic signatures.
"""
from pathlib import Path

# Allowed file types
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'image/jpeg',
    'image/png',
    'image/gif',
    'image/webp',
}

ALLOWED_EXTENSIONS = {
    '.pdf', '.jpg', '.jpeg',
    '.png', '.gif', '.webp',
}

# Max file size 50MB
MAX_FILE_SIZE = 50 * 1024 * 1024

# Known malware file signatures (magic bytes)
MALWARE_SIGNATURES = [
    b'MZ',        # Windows executable
    b'\x7fELF',   # Linux executable
    b'PK\x03\x04' + b'\x00' * 10 + b'<?php',  # PHP in zip
]


def scan_file(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
) -> dict:
    """
    Scan file for basic threats.
    Returns scan result dict.
    """
    # 1. Check file size
    if len(file_bytes) > MAX_FILE_SIZE:
        return {
            "result": "infected",
            "threat_name": "file_too_large",
            "details": f"File exceeds {MAX_FILE_SIZE // 1024 // 1024}MB limit",
        }

    # 2. Check MIME type
    if mime_type not in ALLOWED_MIME_TYPES:
        return {
            "result": "infected",
            "threat_name": "disallowed_file_type",
            "details": f"File type {mime_type} not allowed",
        }

    # 3. Check extension
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return {
            "result": "infected",
            "threat_name": "disallowed_extension",
            "details": f"Extension {ext} not allowed",
        }

    # 4. Check magic bytes for executables
    for sig in MALWARE_SIGNATURES:
        if file_bytes.startswith(sig[:4]):
            return {
                "result": "infected",
                "threat_name": "suspicious_file_signature",
                "details": "File signature matches known threat",
            }

    return {
        "result": "clean",
        "threat_name": None,
        "details": "File passed all checks",
    }