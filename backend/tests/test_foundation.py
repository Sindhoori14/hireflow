"""Foundation smoke tests for health, config, request IDs, and error handling."""

from fastapi.testclient import TestClient

from app.core.config import Settings


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "x-request-id" in response.headers


def test_health_and_ready(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    ready = client.get("/api/v1/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_404_error_envelope(client: TestClient) -> None:
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"] == "http_error"
    assert "request_id" in body["error"]


def test_matching_weights_normalize() -> None:
    s = Settings(
        match_weight_semantic=0.8,
        match_weight_required_skills=0.8,
        match_weight_preferred_skills=0,
        match_weight_experience=0,
    )
    w = s.matching_weights
    assert abs(sum(w.values()) - 1.0) < 1e-6
    assert abs(w["semantic"] - 0.5) < 1e-6
