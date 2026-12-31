"""Storage abstraction for uploaded resume files (local safe storage and S3-compatible)."""

from __future__ import annotations

import hashlib
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.core.config import settings


class StorageBackend(ABC):
    @abstractmethod
    def save(self, data: bytes, extension: str) -> tuple[str, str, str]:
        """Persist bytes and return (stored_filename, storage_path, sha256_hash)."""

    @abstractmethod
    def read(self, storage_path: str) -> bytes:
        """Read persisted bytes."""

    @abstractmethod
    def delete(self, storage_path: str) -> None:
        """Delete persisted file if it exists."""

    @abstractmethod
    def exists(self, storage_path: str) -> bool:
        """Return True if the stored object exists."""


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or settings.local_storage_path).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, storage_path: str) -> Path:
        target = Path(storage_path).resolve()
        if not str(target).startswith(str(self.base_dir)):
            raise ValueError("Attempted path traversal outside storage directory")
        return target

    def save(self, data: bytes, extension: str) -> tuple[str, str, str]:
        digest = hashlib.sha256(data).hexdigest()
        stored_name = f"{uuid.uuid4().hex}{extension.lower()}"
        target = (self.base_dir / stored_name).resolve()
        if not str(target).startswith(str(self.base_dir)):
            raise ValueError("Invalid target storage path")
        target.write_bytes(data)
        return stored_name, str(target), digest

    def read(self, storage_path: str) -> bytes:
        target = self._safe_resolve(storage_path)
        return target.read_bytes()

    def delete(self, storage_path: str) -> None:
        target = self._safe_resolve(storage_path)
        if target.exists():
            target.unlink()

    def exists(self, storage_path: str) -> bool:
        target = self._safe_resolve(storage_path)
        return target.is_file()


class S3StorageBackend(StorageBackend):
    """Private S3-compatible object storage backend (AWS S3, Cloudflare R2, MinIO)."""

    def __init__(
        self,
        *,
        bucket: str | None = None,
        region: str | None = None,
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        prefix: str | None = None,
        client: Any | None = None,
    ) -> None:
        self.bucket = (bucket if bucket is not None else settings.s3_bucket).strip()
        if not self.bucket:
            raise ValueError("S3_BUCKET is required for S3StorageBackend")
        self.region = (region if region is not None else settings.s3_region).strip() or "us-east-1"
        self.endpoint_url = (endpoint_url if endpoint_url is not None else settings.s3_endpoint_url).strip() or None
        self.prefix = (prefix if prefix is not None else settings.s3_prefix).strip().strip("/")
        if client is not None:
            self._client = client
        else:
            import boto3

            kwargs: dict[str, Any] = {"region_name": self.region}
            if self.endpoint_url:
                kwargs["endpoint_url"] = self.endpoint_url
            ak = (access_key_id if access_key_id is not None else settings.s3_access_key_id).strip()
            sk = (secret_access_key if secret_access_key is not None else settings.s3_secret_access_key).strip()
            if ak and sk:
                kwargs["aws_access_key_id"] = ak
                kwargs["aws_secret_access_key"] = sk
            self._client = boto3.client("s3", **kwargs)

    def _build_key(self, stored_name: str) -> str:
        return f"{self.prefix}/{stored_name}" if self.prefix else stored_name

    def _validate_key(self, key: str) -> str:
        cleaned = key.lstrip("/")
        if not cleaned or ".." in cleaned.split("/"):
            raise ValueError("Invalid object storage key")
        if self.prefix and not cleaned.startswith(f"{self.prefix}/"):
            raise ValueError("Object key outside configured storage prefix")
        return cleaned

    def save(self, data: bytes, extension: str) -> tuple[str, str, str]:
        digest = hashlib.sha256(data).hexdigest()
        stored_name = f"{uuid.uuid4().hex}{extension.lower()}"
        key = self._build_key(stored_name)
        self._client.put_object(Bucket=self.bucket, Key=key, Body=data)
        return stored_name, key, digest

    def read(self, storage_path: str) -> bytes:
        key = self._validate_key(storage_path)
        resp = self._client.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()

    def delete(self, storage_path: str) -> None:
        key = self._validate_key(storage_path)
        self._client.delete_object(Bucket=self.bucket, Key=key)

    def exists(self, storage_path: str) -> bool:
        key = self._validate_key(storage_path)
        try:
            self._client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False

    def generate_presigned_download_url(self, storage_path: str, expires_in: int = 300) -> str:
        key = self._validate_key(storage_path)
        return str(
            self._client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": key},
                ExpiresIn=max(60, min(int(expires_in), 3600)),
            )
        )


def get_storage() -> StorageBackend:
    if settings.storage_backend == "s3":
        return S3StorageBackend()
    return LocalStorageBackend()
