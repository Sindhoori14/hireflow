"""Unit and quality evaluation tests for the resume parsing pipeline."""

from app.services.parsing.pipeline import parse_resume_text

SAMPLE_RESUME = """
Priya Sharma
priya.sharma@example.com | +1 (415) 555-0192

Summary
Backend Engineer with 5 years of experience building Python microservices.

Experience
Senior Software Engineer, Acme Tech (2022 - Present)
Software Engineer, DataCore (2019 - 2022)

Skills
Python, FastAPI, PostgreSQL, Redis, Docker, Kubernetes, AWS, Pytest

Education
B.Tech in Computer Science, 2019
"""


def test_parse_resume_extracts_core_fields() -> None:
    result = parse_resume_text(SAMPLE_RESUME)
    assert result.name == "Priya Sharma"
    assert result.email == "priya.sharma@example.com"
    assert result.phone is not None
    assert "python" in result.skills
    assert "fastapi" in result.skills
    assert "postgresql" in result.skills
    assert len(result.education) == 1
    assert result.education[0]["year"] == "2019"
    assert result.total_years_experience >= 5.0
    assert result.confidence_score >= 0.8


def test_skill_extraction_avoids_false_positives() -> None:
    text = "I love reading good stories and working together in gardens."
    result = parse_resume_text(text)
    assert "go" not in result.skills
    assert "r" not in result.skills
