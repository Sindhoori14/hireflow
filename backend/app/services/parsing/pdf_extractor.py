"""PDF text extraction using PyMuPDF (fitz) with clear error reporting."""

from app.core.errors import AppError


def extract_text_from_pdf(data: bytes) -> str:
    if not data or not data.startswith(b"%PDF-"):
        raise AppError("Invalid PDF file content", code="invalid_pdf", status_code=400)
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise AppError("PyMuPDF is not installed", code="parser_unavailable", status_code=500) from exc

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise AppError("Unable to open PDF document; file may be corrupted or encrypted", code="pdf_parse_error", status_code=422) from exc

    try:
        pages: list[str] = []
        for page in doc:
            text = page.get_text("text")
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages).strip()
    finally:
        doc.close()
