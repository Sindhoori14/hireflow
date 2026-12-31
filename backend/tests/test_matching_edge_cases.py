"""Edge-case tests for the explainable candidate matching engine."""

from app.services.matching.engine import evaluate_match


def test_evaluate_match_handles_empty_skills_and_blank_resume():
    ev = evaluate_match(
        resume_text="",
        candidate_skills=[],
        candidate_years_experience=0.0,
        job_title="Software Engineer",
        job_description="Build backend services.",
        job_requirements_text="",
        required_skills=[],
        preferred_skills=[],
        min_years_experience=0.0,
        candidate_projects=[],
    )
    assert 0.0 <= ev.overall_score <= 100.0
    assert ev.matched_required_skills == []
    assert ev.missing_required_skills == []


def test_evaluate_match_extracts_required_skill_from_requirements_text():
    ev = evaluate_match(
        resume_text="",
        candidate_skills=[],
        candidate_years_experience=0.0,
        job_title="Software Engineer",
        job_description="Build backend services.",
        job_requirements_text="Python",
        required_skills=[],
        preferred_skills=[],
        min_years_experience=0.0,
        candidate_projects=[],
    )
    assert "python" in ev.missing_required_skills


def test_evaluate_match_scores_strong_fit_higher_than_missing_required():
    strong = evaluate_match(
        resume_text="Senior Python FastAPI PostgreSQL Docker engineer with 6 years experience.",
        candidate_skills=["python", "fastapi", "postgresql", "docker"],
        candidate_years_experience=6.0,
        job_title="Senior Backend Engineer",
        job_description="Build FastAPI microservices backed by PostgreSQL.",
        job_requirements_text="Python FastAPI PostgreSQL",
        required_skills=["python", "fastapi", "postgresql"],
        preferred_skills=["docker"],
        min_years_experience=4.0,
        candidate_projects=["Distributed ATS"],
    )
    weak = evaluate_match(
        resume_text="Graphic designer focusing on print layouts and branding.",
        candidate_skills=["photoshop", "illustrator"],
        candidate_years_experience=1.0,
        job_title="Senior Backend Engineer",
        job_description="Build FastAPI microservices backed by PostgreSQL.",
        job_requirements_text="Python FastAPI PostgreSQL",
        required_skills=["python", "fastapi", "postgresql"],
        preferred_skills=["docker"],
        min_years_experience=4.0,
        candidate_projects=[],
    )
    assert strong.overall_score > weak.overall_score
    assert set(weak.missing_required_skills) == {"python", "fastapi", "postgresql"}
