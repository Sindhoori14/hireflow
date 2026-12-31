"""Security tests for resume upload validation, zip-bomb guards, and filename sanitization."""

import io
import zipfile

import pytest

from app.core.config import settings
from app.core.errors import AppError
from app.services.file_validation import (
    MAX_DOCX_ENTRIES,
    sanitize_filename,
    validate_resume_upload,
)


def _make_docx_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, body in entries:
            zf.writestr(name, body)
    return buf.getvalue()


def test_sanitize_filename_strips_nulls_and_paths() -> None:
    assert sanitize_filename("../../evil\x00resume.pdf") == "evilresume.pdf"
    assert sanitize_filename("...") == "resume"
    assert sanitize_filename("my résumé (2026).pdf").endswith(".pdf")


def test_validate_resume_upload_rejects_bad_types_headers_and_sizes() -> None:
    with pytest.raises(AppError) as e1:
        validate_resume_upload("script.exe", "application/pdf", b"%PDF-1.4")
    assert e1.value.code == "invalid_file_type"

    with pytest.raises(AppError) as e2:
        validate_resume_upload("cv.pdf", "text/html", b"%PDF-1.4")
    assert e2.value.code == "invalid_content_type"

    with pytest.raises(AppError) as e3:
        validate_resume_upload("cv.pdf", "application/pdf", b"")
    assert e3.value.code == "empty_file"

    with pytest.raises(AppError) as e4:
        validate_resume_upload("cv.pdf", "application/pdf", b"%PDF-1.4" + b"0" * settings.max_upload_size_bytes)
    assert e4.value.code == "file_too_large"
    assert e4.value.status_code == 413

    with pytest.raises(AppError) as e5:
        validate_resume_upload("cv.pdf", "application/pdf", b"NOT_A_PDF")
    assert e5.value.code == "invalid_pdf_signature"

    with pytest.raises(AppError) as e6:
        validate_resume_upload("cv.docx", "application/octet-stream", b"NOT_A_ZIP")
    assert e6.value.code == "invalid_docx_signature"


def test_docx_archive_security_guards() -> None:
    # Corrupt archive
    with pytest.raises(AppError) as bad_zip:
        validate_resume_upload("cv.docx", "application/octet-stream", b"PK\x03\x04corrupt")
    assert bad_zip.value.code == "corrupt_docx_archive"

    # Too many entries
    many = [(f"entry_{i}.xml", b"x") for i in range(MAX_DOCX_ENTRIES + 2)]
    with pytest.raises(AppError) as too_many:
        validate_resume_upload("cv.docx", "application/octet-stream", _make_docx_bytes(many))
    assert too_many.value.code == "invalid_docx_structure"

    # Path traversal entry inside zip
    evil_zip = _make_docx_bytes([("../evil.txt", b"boom"), ("word/document.xml", b"<w/>")])
    with pytest.raises(AppError) as traversal:
        validate_resume_upload("cv.docx", "application/octet-stream", evil_zip)
    assert traversal.value.code == "unsafe_docx_entry"

    # Missing required word/document.xml
    missing_doc = _make_docx_bytes([("docProps/core.xml", b"<core/>")])
    with pytest.raises(AppError) as no_doc:
        validate_resume_upload("cv.docx", "application/octet-stream", missing_doc)
    assert no_doc.value.code == "invalid_docx_structure"

    # Valid minimal DOCX succeeds
    valid_docx = _make_docx_bytes([("word/document.xml", b"<w:document/>")])
    safe_name, ext = validate_resume_upload("cv.docx", "application/octet-stream", valid_docx)
    assert safe_name == "cv.docx" and ext == ".docx"
