"""Security tests for CSV export formula-injection neutralization (CWE-1236)."""

from app.api.v1.analytics import _safe_csv_cell


def test_safe_csv_cell_prefixes_dangerous_formula_characters():
    for payload in ("=SUM(A1:A2)", "+1+1", "-2+3", "@cmd", "\tmalicious", "\rcr"):
        result = _safe_csv_cell(payload)
        assert result.startswith("'")
        assert result == "'" + payload


def test_safe_csv_cell_preserves_normal_text_and_handles_none():
    assert _safe_csv_cell(None) == ""
    assert _safe_csv_cell("shortlisted") == "shortlisted"
    assert _safe_csv_cell(88.5) == "88.5"
