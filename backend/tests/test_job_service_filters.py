"""Unit tests for reusable job filtering and sorting query builders."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Job
from app.services.job_service import apply_job_filters, apply_job_sort


def test_apply_job_filters_and_sort_against_db(client: TestClient, db_session: Session) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "js24@example.com", "full_name": "JS Rec", "password": "Password123", "role": "recruiter"},
    )
    tok = client.post("/api/v1/auth/login", json={"email": "js24@example.com", "password": "Password123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}
    org = client.post("/api/v1/organizations", json={"name": "JS Org"}, headers=headers).json()

    j1 = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Cloud Architect",
            "description": "Design distributed systems.",
            "requirements": "Python AWS",
            "category": "engineering",
            "employment_type": "full_time",
            "experience_level": "senior",
            "location": "Remote",
            "is_remote": True,
            "salary_min": 140000,
            "salary_max": 180000,
        },
        headers=headers,
    ).json()
    client.post(f"/api/v1/jobs/{j1['id']}/publish", headers=headers)

    client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Design Intern",
            "description": "Support UI team.",
            "requirements": "Figma",
            "category": "design",
            "employment_type": "internship",
            "experience_level": "entry",
            "location": "Austin",
            "is_remote": False,
            "salary_min": 30000,
            "salary_max": 45000,
        },
        headers=headers,
    )

    base = db_session.query(Job).filter(Job.organization_id == org["id"])
    filtered = apply_job_filters(
        base,
        search="Cloud",
        category="engineering",
        employment_type="full_time",
        experience_level="senior",
        location="Remote",
        is_remote=True,
        min_salary=100000,
        status="published",
    ).all()
    assert [j.id for j in filtered] == [j1["id"]]

    sorted_asc = apply_job_sort(base, sort_by="invalid_column", sort_order="asc").all()
    assert len(sorted_asc) == 2
