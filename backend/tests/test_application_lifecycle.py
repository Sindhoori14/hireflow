"""Tests for application status state machine and candidate self-withdrawal."""

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.services.application_lifecycle import validate_transition


def test_validate_transition_allows_forward_and_rejects_terminal_escape():
    validate_transition("applied", "screening")
    validate_transition("shortlisted", "interview")
    validate_transition("offer", "hired")
    validate_transition("applied", "withdrawn")

    for terminal in ("hired", "rejected", "withdrawn"):
        with pytest.raises(AppError) as exc:
            validate_transition(terminal, "applied")
        assert exc.value.code == "invalid_status_transition"

    with pytest.raises(AppError) as exc:
        validate_transition("applied", "nonexistent_stage")
    assert exc.value.code == "invalid_status"


def _login(client: TestClient, email: str, full_name: str, role: str) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": "Password123", "role": role},
    )
    tok = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def test_candidate_withdraw_and_block_double_withdraw(client: TestClient) -> None:
    rec_h = _login(client, "rec_lc@example.com", "Rec LC", "recruiter")
    org = client.post("/api/v1/organizations", json={"name": "Lifecycle Org"}, headers=rec_h).json()
    job = client.post(
        "/api/v1/jobs",
        json={
            "organization_id": org["id"],
            "title": "Backend Engineer",
            "description": "Build resilient APIs and services for hiring teams.",
            "requirements": "Python FastAPI SQLAlchemy",
        },
        headers=rec_h,
    ).json()
    client.post(f"/api/v1/jobs/{job['id']}/publish", headers=rec_h)

    cand_h = _login(client, "cand_lc@example.com", "Cand LC", "candidate")
    other_h = _login(client, "other_lc@example.com", "Other LC", "candidate")
    app_data = client.post("/api/v1/applications", json={"job_id": job["id"]}, headers=cand_h).json()

    # Another candidate cannot withdraw someone else's application
    forbidden = client.post(f"/api/v1/applications/{app_data['id']}/withdraw", headers=other_h)
    assert forbidden.status_code == 403

    # Owner candidate can withdraw active application
    ok = client.post(f"/api/v1/applications/{app_data['id']}/withdraw", headers=cand_h)
    assert ok.status_code == 200
    assert ok.json()["status"] == "withdrawn"

    # Second withdrawal is rejected with 409
    again = client.post(f"/api/v1/applications/{app_data['id']}/withdraw", headers=cand_h)
    assert again.status_code == 409

    # Recruiter cannot move a withdrawn application back to shortlisted
    reopen = client.patch(
        f"/api/v1/applications/{app_data['id']}/status",
        json={"status": "shortlisted"},
        headers=rec_h,
    )
    assert reopen.status_code == 409
