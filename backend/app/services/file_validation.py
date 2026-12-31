"""Secure file upload validation for resumes (PDF and DOCX only)."""

import io
import re
import zipfile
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
MAX_DOCX_ENTRIES = 500
MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB zip-bomb guard


def sanitize_filename(filename: str) -> str:
    raw = (filename or "").replace("\x00", "")
    base = Path(raw).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned[:180] or "resume"


def _validate_docx_archive(data: bytes) -> None:
    """Verify DOCX archive integrity, required XML part, and safe entry bounds."""
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
            infos = archive.infolist()
    except zipfile.BadZipFile as exc:
        raise AppError(
            "Uploaded DOCX archive is corrupted or unreadable",
            code="corrupt_docx_archive",
            status_code=400,
        ) from exc

    if len(infos) > MAX_DOCX_ENTRIES:
        raise AppError(
            "DOCX archive contains too many entries",
            code="invalid_docx_structure",
            status_code=400,
        )

    total_uncompressed = 0
    names: set[str] = set()
    for info in infos:
        entry_name = info.filename.replace("\\", "/")
        if entry_name.startswith("/") or ".." in entry_name.split("/"):
            raise AppError(
                "DOCX archive contains unsafe entry paths",
                code="unsafe_docx_entry",
                status_code=400,
            )
        total_uncompressed += max(info.file_size, 0)
        if total_uncompressed > MAX_DOCX_UNCOMPRESSED_BYTES:
            raise AppError(
                "DOCX uncompressed content exceeds safety limit",
                code="docx_size_limit_exceeded",
                status_code=400,
            )
        names.add(entry_name)

    if "word/document.xml" not in names:
        raise AppError(
            "DOCX archive is missing required word/document.xml content",
            code="invalid_docx_structure",
            status_code=400,
        )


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
    if ext == ".docx":
        if not data.startswith(ZIP_MAGIC):
            raise AppError("File content does not match a valid DOCX archive header", code="invalid_docx_signature", status_code=400)
        _validate_docx_archive(data)
    return safe_name, ext
