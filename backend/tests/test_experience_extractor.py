"""Unit tests for employment history extraction and overlapping-period experience estimation."""

from datetime import datetime

from app.services.parsing.experience_extractor import estimate_total_years, extract_experience


def test_extract_experience_roles_dates_and_summary_exclusion() -> None:
    sample = (
        "Summary: Senior Software Engineer with strong Python background\n"
        "Senior Backend Engineer | Acme | 2020 - 2023\n"
        "Staff Engineer | Beta | 2022 - Present\n"
        "Random hobby line with no role or dates\n"
    )
    entries = extract_experience(sample)
    assert len(entries) == 2
    assert entries[0]["start_year"] == "2020"
    assert entries[0]["end_year"] == "2023"
    assert entries[1]["start_year"] == "2022"
    assert entries[1]["end_year"].lower() == "present"


def test_estimate_total_years_merges_overlaps_and_handles_edge_cases() -> None:
    # Overlapping 2018-2021 and 2020-2023 merge to 2018-2023 (5 yrs), plus non-overlapping 2024-2025 (1 yr) = 6.0 yrs
    entries = [
        {"raw": "Role A", "start_year": "2018", "end_year": "2021"},
        {"raw": "Role B", "start_year": "2020", "end_year": "2023"},
        {"raw": "Role C", "start_year": "2024", "end_year": "2025"},
        {"raw": "No dates", "start_year": "", "end_year": ""},
        {"raw": "Invalid reversed", "start_year": "2024", "end_year": "2020"},
    ]
    assert estimate_total_years("No explicit total", entries) == 6.0

    # Current/present resolves to current year
    current_year = datetime.now().year
    cur_entries = [{"raw": "Lead", "start_year": str(current_year - 3), "end_year": "Current"}]
    assert estimate_total_years("", cur_entries) == 3.0

    # Explicit mention takes precedence
    assert estimate_total_years("7.5+ years of experience building APIs", entries) == 7.5

    # Empty / undated input returns 0.0
    assert estimate_total_years("", []) == 0.0
    assert estimate_total_years("", [{"raw": "Engineer", "start_year": "", "end_year": ""}]) == 0.0
