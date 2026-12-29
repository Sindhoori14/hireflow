"""DOCX text extraction using python-docx (paragraphs and tables)."""

import io
from app.core.errors import AppError


def extract_text_from_docx(data: bytes) -> str:
    if not data or not data.startswith(b"PK\x03\x04"):
        raise AppError("Invalid DOCX archive content", code="invalid_docx", status_code=400)
    try:
        from docx import Document
    except ImportError as exc:
        raise AppError("python-docx is not installed", code="parser_unavailable", status_code=500) from exc

    try:
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise AppError("Unable to parse DOCX document", code="docx_parse_error", status_code=422) from exc

    chunks: list[str] = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
            if cells:
                chunks.append(" | ".join(cells))
    return "\n".join(chunks).strip()
