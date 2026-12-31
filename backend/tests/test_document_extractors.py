"""Real in-memory PDF and DOCX extraction tests covering valid, empty, and corrupted documents."""

import io

import pytest

from app.core.errors import AppError
from app.services.parsing.docx_extractor import extract_text_from_docx
from app.services.parsing.pdf_extractor import extract_text_from_pdf


def test_pdf_extractor_real_multipage_blank_and_corrupted() -> None:
    fitz = pytest.importorskip("fitz")

    # Multi-page PDF with selectable text
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Alice Engineer\nPython FastAPI")
    p2 = doc.new_page()
    p2.insert_text((72, 72), "PostgreSQL Docker")
    pdf_bytes = doc.tobytes()
    doc.close()

    extracted = extract_text_from_pdf(pdf_bytes)
    assert "Alice Engineer" in extracted
    assert "PostgreSQL Docker" in extracted

    # Blank/scanned PDF raises empty_or_scanned_pdf (422)
    blank = fitz.open()
    blank.new_page()
    blank_bytes = blank.tobytes()
    blank.close()
    with pytest.raises(AppError) as empty_err:
        extract_text_from_pdf(blank_bytes)
    assert empty_err.value.code == "empty_or_scanned_pdf"

    # Corrupted bytes with %PDF- prefix raise pdf_parse_error (422)
    with pytest.raises(AppError) as corrupt_err:
        extract_text_from_pdf(b"%PDF-1.4 corrupted-binary-garbage")
    assert corrupt_err.value.code == "pdf_parse_error"


def test_docx_extractor_real_paragraphs_tables_and_corrupted() -> None:
    docx = pytest.importorskip("docx")

    d = docx.Document()
    d.add_paragraph("Bob Developer")
    d.add_paragraph("")
    table = d.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Python"
    table.rows[0].cells[1].text = "5 years"
    buf = io.BytesIO()
    d.save(buf)

    text = extract_text_from_docx(buf.getvalue())
    assert "Bob Developer" in text
    assert "Python | 5 years" in text

    # Corrupted ZIP header fails safely with docx_parse_error (422)
    with pytest.raises(AppError) as err:
        extract_text_from_docx(b"PK\x03\x04not-a-valid-docx")
    assert err.value.code == "docx_parse_error"
