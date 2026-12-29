"""Synthetic evaluation suite measuring Precision@K and ranking quality."""

from app.services.matching.bias_guard import strip_protected_fields
from app.services.matching.engine import evaluate_match
from app.services.matching.skill_normalizer import normalize_skills


def test_skill_normalization_aliases() -> None:
    norm = normalize_skills(["Postgres", "K8s", "ReactJS", "py", "sklearn"])
    assert set(["postgresql", "kubernetes", "react", "python", "scikit-learn"]).issubset(set(norm))


def test_protected_attributes_stripped() -> None:
    cleaned = strip_protected_fields({"skills": ["python"], "gender": "F", "religion": "X", "age": 29})
    assert "skills" in cleaned
    assert "gender" not in cleaned
    assert "religion" not in cleaned
    assert "age" not in cleaned


def test_matching_precision_at_2_on_synthetic_cohort() -> None:
    job_desc = "Senior Python Backend Engineer building FastAPI APIs, PostgreSQL databases, Redis queues, and Docker containers."
    req_skills = ["python", "fastapi", "postgresql", "docker"]
    pref_skills = ["redis", "kubernetes"]

    candidates = [
        ("strong_1", True, "Senior Python FastAPI PostgreSQL Docker Redis Kubernetes engineer with 6 years building APIs.", ["python", "fastapi", "postgresql", "docker", "redis"], 6.0),
        ("strong_2", True, "Backend developer experienced in Python, FastAPI, Postgres, Docker, and cloud deployment.", ["python", "fastapi", "postgres", "docker"], 4.5),
        ("weak_1", False, "Graphic designer specializing in Adobe Photoshop, branding, and print typography.", ["photoshop", "illustrator"], 5.0),
        ("weak_2", False, "Sales account executive managing enterprise CRM pipelines and quarterly renewals.", ["salesforce", "negotiation"], 7.0),
    ]

    scored = []
    for cid, is_relevant, text, skills, years in candidates:
        ev = evaluate_match(
            resume_text=text,
            candidate_skills=skills,
            candidate_years_experience=years,
            job_title="Senior Backend Engineer",
            job_description=job_desc,
            required_skills=req_skills,
            preferred_skills=pref_skills,
            min_years_experience=4.0,
        )
        scored.append((ev.overall_score, cid, is_relevant, ev))

    scored.sort(key=lambda x: x[0], reverse=True)
    top2_relevant = sum(1 for _, _, rel, _ in scored[:2] if rel)
    precision_at_2 = top2_relevant / 2.0
    assert precision_at_2 == 1.0
    assert scored[0][3].overall_score > scored[-1][3].overall_score + 40.0
    assert "postgresql" in scored[1][3].matched_required_skills
    assert len(scored[-1][3].missing_required_skills) == 4
