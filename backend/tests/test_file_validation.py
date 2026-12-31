"""Tests for hardened resume upload validation and DOCX integrity checks."""

import io
import zipfile

import pytest

from app.core.errors import AppError
from app.services.file_validation import sanitize_filename, validate_resume_upload


def _build_docx(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buf.getvalue()


def test_sanitize_filename_strips_null_bytes_and_traversal():
    assert sanitize_filename("../../evil\x00name$.pdf") == "evilname_.pdf"
    assert sanitize_filename("   ") == "resume"


def test_validate_valid_docx_passes():
    data = _build_docx({"word/document.xml": b"<document/>"})
    name, ext = validate_resume_upload(
        "candidate.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        data,
    )
    assert name == "candidate.docx"
    assert ext == ".docx"


def test_validate_docx_missing_document_xml_rejected():
    data = _build_docx({"readme.txt": b"not a docx"})
    with pytest.raises(AppError) as exc:
        validate_resume_upload("fake.docx", "application/octet-stream", data)
    assert exc.value.code == "invalid_docx_structure"


def test_validate_docx_unsafe_entry_path_rejected():
    data = _build_docx({"../escape.xml": b"bad", "word/document.xml": b"<document/>"})
    with pytest.raises(AppError) as exc:
        validate_resume_upload("bad.docx", "application/octet-stream", data)
    assert exc.value.code == "unsafe_docx_entry"


def test_validate_corrupt_docx_with_zip_magic_rejected():
    with pytest.raises(AppError) as exc:
        validate_resume_upload("corrupt.docx", "application/octet-stream", b"PK\x03\x04notazip")
    assert exc.value.code == "corrupt_docx_archive"


def test_validate_valid_pdf_passes():
    name, ext = validate_resume_upload("resume.pdf", "application/pdf", b"%PDF-1.7\ncontent")
    assert name == "resume.pdf"
    assert ext == ".pdf"
