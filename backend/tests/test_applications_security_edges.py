"""Security and edge-case tests for application submission, status updates, withdrawal, and history."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import OrganizationMembership


def _auth(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123", "role": role},
    ).json()
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}, reg["id"]


def test_applications_ownership_rbac_and_missing_records(client: TestClient, db_session: Session) -> None:
    rec, _ = _auth(client, "p26_rec@example.com", "P26 Rec", "recruiter")
    hm, hm_id = _auth(client, "p26_hm@example.com", "P26 HM", "hiring_manager")
    cand, _ = _auth(client, "p26_cand@example.com", "P26 Cand", "candidate")
    no_prof, _ = _auth(client, "p26_noprof@example.com", "P26 NoProf", "candidate")

    # Candidate receives empty /mine and 404 on withdrawing non-existent application
    assert client.get("/api/v1/applications/mine", headers=no_prof).json() == []
    assert client.post("/api/v1/applications/missing-id/withdraw", headers=no_prof).status_code == 404

    org = client.post("/api/v1/organizations", json={"name": "P26 Org"}, headers=rec).json()
    db_session.add(OrganizationMembership(organization_id=org["id"], user_id=hm_id, role="hiring_manager", is_active=True))
    db_session.commit()

    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Security Engineer",
            "description": "AppSec and Python.",
            "requirements": "Python",
            "skills": [{"name": "python", "is_required": True}],
        },
        headers=rec,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec)

    # Submitting with non-existent resume_id returns 404
    bad_resume = client.post(
        "/api/v1/applications",
        json={"job_id": job["id"], "resume_id": "nonexistent-resume"},
        headers=cand,
    )
    assert bad_resume.status_code == 404

    app_id = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand).json()["id"]

    # Missing application returns 404 on status & history
    assert client.patch("/api/v1/applications/missing/status", json={"status": "screening"}, headers=rec).status_code == 404
    assert client.get("/api/v1/applications/missing/history", headers=rec).status_code == 404

    # Hiring manager in org cannot change application status
    assert (
        client.patch(
            f"/api/v1/applications/{app_id}/status",
            json={"status": "screening"},
            headers=hm,
        ).status_code
        == 403
    )

    # Another candidate cannot view private application history
    assert client.get(f"/api/v1/applications/{app_id}/history", headers=no_prof).status_code == 403
