"""Tests for explainable candidate job recommendations and skill-gap analysis."""

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_recommendations_rank_and_exclude_applied_and_draft_jobs(client: TestClient) -> None:
    rec = _auth(client, "rg_rec@example.com", "RG Rec", "recruiter")
    cand = _auth(client, "rg_cand@example.com", "RG Cand", "candidate")
    org = client.post("/api/v1/organizations", json={"name": "Recs Org"}, headers=rec).json()

    client.patch(
        "/api/v1/candidates/me",
        json={
            "headline": "Python FastAPI engineer",
            "summary": "Backend APIs with PostgreSQL",
            "years_experience": 4,
            "skills": ["python", "fastapi", "postgresql"],
        },
        headers=cand,
    )

    strong = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Backend Python Engineer",
            "description": "FastAPI microservices with PostgreSQL.",
            "requirements": "Python FastAPI PostgreSQL",
            "skills": [
                {"name": "python", "is_required": True},
                {"name": "fastapi", "is_required": True},
                {"name": "postgresql", "is_required": True},
                {"name": "docker", "is_required": False},
            ],
            "min_years_experience": 3,
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{strong['id']}/publish", headers=rec)

    weak = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Brand Designer",
            "description": "Visual branding and print design.",
            "requirements": "Figma Illustrator",
            "skills": [
                {"name": "figma", "is_required": True},
                {"name": "illustrator", "is_required": True},
            ],
            "min_years_experience": 2,
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{weak['id']}/publish", headers=rec)

    draft = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Draft Secret Role",
            "description": "Not published yet.",
            "requirements": "Python",
        },
        headers=rec,
    ).json()

    recs = client.get("/api/v1/candidates/me/recommendations", headers=cand)
    assert recs.status_code == 200
    items = recs.json()
    job_ids = [item["job_id"] for item in items]
    assert draft["id"] not in job_ids
    assert job_ids[0] == strong["id"]
    assert items[0]["overall_score"] > items[1]["overall_score"]

    # Skill gap on strong match: 3/4 skills covered (75%)
    gap = client.get(f"/api/v1/jobs/{strong['id']}/skill-gap", headers=cand)
    assert gap.status_code == 200
    g = gap.json()
    assert g["skill_coverage_percent"] == 75.0
    assert g["missing_required_skills"] == []
    assert g["missing_preferred_skills"] == ["docker"]
    assert g["suggested_learning_areas"] == ["docker"]

    # Draft job skill gap returns 404
    assert client.get(f"/api/v1/jobs/{draft['id']}/skill-gap", headers=cand).status_code == 404

    # Applying removes the job from recommendations
    client.post("/api/v1/applications", json={"job_id": strong["id"]}, headers=cand)
    after = client.get("/api/v1/candidates/me/recommendations", headers=cand).json()
    assert strong["id"] not in [item["job_id"] for item in after]
