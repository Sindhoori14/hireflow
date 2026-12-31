"""Unit tests for S3StorageBackend, LocalStorageBackend.exists, and production storage validation."""

import io
from pathlib import Path

import pytest

from app.core.config import Settings
from app.services.storage import LocalStorageBackend, S3StorageBackend


class _FakeS3Client:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}
        self.last_presigned: dict[str, object] | None = None

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:
        self.objects[(Bucket, Key)] = Body

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, io.BytesIO]:
        if (Bucket, Key) not in self.objects:
            raise KeyError("NoSuchKey")
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def head_object(self, *, Bucket: str, Key: str) -> dict[str, int]:
        if (Bucket, Key) not in self.objects:
            raise KeyError("NotFound")
        return {"ContentLength": len(self.objects[(Bucket, Key)])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        self.objects.pop((Bucket, Key), None)

    def generate_presigned_url(self, operation: str, *, Params: dict[str, str], ExpiresIn: int) -> str:
        self.last_presigned = {"op": operation, "params": Params, "expires": ExpiresIn}
        return f"https://example-s3.local/{Params['Bucket']}/{Params['Key']}?exp={ExpiresIn}"


def test_s3_storage_lifecycle_and_security_guards() -> None:
    fake = _FakeS3Client()
    storage = S3StorageBackend(bucket="hireflow-private", prefix="resumes", client=fake)

    name, key, digest = storage.save(b"%PDF-1.4 sample", ".pdf")
    assert name.endswith(".pdf")
    assert key.startswith("resumes/")
    assert len(digest) == 64

    assert storage.exists(key) is True
    assert storage.read(key) == b"%PDF-1.4 sample"

    # Presigned URL expiration is clamped within [60, 3600]
    url = storage.generate_presigned_download_url(key, expires_in=99999)
    assert "exp=3600" in url

    # Prefix isolation and traversal rejection
    with pytest.raises(ValueError):
        storage.read("other-prefix/secret.pdf")
    with pytest.raises(ValueError):
        storage.read("resumes/../secrets.env")

    storage.delete(key)
    assert storage.exists(key) is False


def test_s3_requires_bucket_and_prod_settings_validate() -> None:
    with pytest.raises(ValueError):
        S3StorageBackend(bucket="", client=_FakeS3Client())

    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            debug=False,
            secret_key="a-very-strong-production-secret-key-32-chars",
            storage_backend="s3",
            s3_bucket="",
        )


def test_local_storage_exists_helper(tmp_path: Path) -> None:
    local = LocalStorageBackend(base_dir=str(tmp_path))
    _, path, _ = local.save(b"hello", ".pdf")
    assert local.exists(path) is True
    local.delete(path)
    assert local.exists(path) is False
