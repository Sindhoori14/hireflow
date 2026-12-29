"""Secure file upload validation for resumes (PDF and DOCX only)."""

import re
from pathlib import Path

from app.core.config import settings
from app.core.errors import AppError

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP archive


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned[:180] or "resume"


def validate_resume_upload(filename: str, content_type: str | None, data: bytes) -> tuple[str, str]:
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            "Only PDF (.pdf) and Word (.docx) resumes are supported",
            code="invalid_file_type",
            status_code=400,
        )
    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise AppError("Unsupported file content type", code="invalid_content_type", status_code=400)
    if len(data) == 0:
        raise AppError("Uploaded file is empty", code="empty_file", status_code=400)
    if len(data) > settings.max_upload_size_bytes:
        raise AppError(
            f"File exceeds maximum size limit of {settings.max_upload_size_mb} MB",
            code="file_too_large",
            status_code=413,
        )
    if ext == ".pdf" and not data.startswith(PDF_MAGIC):
        raise AppError("File content does not match a valid PDF header", code="invalid_pdf_signature", status_code=400)
    if ext == ".docx" and not data.startswith(ZIP_MAGIC):
        raise AppError("File content does not match a valid DOCX archive header", code="invalid_docx_signature", status_code=400)
    return safe_name, ext
