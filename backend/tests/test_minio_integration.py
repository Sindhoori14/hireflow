"""Real S3-compatible / MinIO integration tests (auto-skipped when TEST_S3_ENDPOINT_URL is unset)."""

import os

import pytest

from app.services.storage import S3StorageBackend


@pytest.mark.skipif(
    not os.getenv("TEST_S3_ENDPOINT_URL"),
    reason="TEST_S3_ENDPOINT_URL not configured; skipping live MinIO/S3 integration test",
)
def test_live_s3_compatible_storage_roundtrip() -> None:
    storage = S3StorageBackend(
        bucket=os.environ.get("TEST_S3_BUCKET", "hireflow-ci"),
        region=os.environ.get("TEST_S3_REGION", "us-east-1"),
        endpoint_url=os.environ["TEST_S3_ENDPOINT_URL"],
        access_key_id=os.environ.get("TEST_S3_ACCESS_KEY_ID", "minioadmin"),
        secret_access_key=os.environ.get("TEST_S3_SECRET_ACCESS_KEY", "minioadmin"),
        prefix="ci-tests",
    )

    _, key, digest = storage.save(b"%PDF-1.4 minio integration test", ".pdf")
    try:
        assert len(digest) == 64
        assert storage.exists(key) is True
        assert storage.read(key) == b"%PDF-1.4 minio integration test"
        url = storage.generate_presigned_download_url(key, expires_in=120)
        assert key in url
        assert storage.exists("ci-tests/does-not-exist.pdf") is False
    finally:
        storage.delete(key)
    assert storage.exists(key) is False
