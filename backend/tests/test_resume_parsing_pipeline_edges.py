"""Unit tests for resume parsing pipeline dispatch, section parsing, and edge cases."""

import pytest

from app.services.parsing.pipeline import extract_raw_text, parse_resume_text


def test_extract_raw_text_txt_and_unsupported_extension() -> None:
    assert extract_raw_text(b"  Jane Doe  \nPython", ".txt") == "Jane Doe  \nPython"
    with pytest.raises(ValueError, match="Unsupported resume extension"):
        extract_raw_text(b"binary", ".rtf")


def test_parse_resume_text_projects_stop_header_and_warnings() -> None:
    text = (
        "Alex Rivera\n"
        "Projects:\n"
        "- HireFlow ATS\n"
        "Education:\n"
    )
    parsed = parse_resume_text(text)
    assert parsed.projects == ["HireFlow ATS"]
    assert any("skills" in w.lower() for w in parsed.warnings)
    assert any("education" in w.lower() for w in parsed.warnings)
    assert any("experience" in w.lower() for w in parsed.warnings)
