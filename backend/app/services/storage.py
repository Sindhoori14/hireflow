"""Storage abstraction for uploaded resume files (local safe storage)."""

import hashlib
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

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


def get_storage() -> StorageBackend:
    return LocalStorageBackend()
