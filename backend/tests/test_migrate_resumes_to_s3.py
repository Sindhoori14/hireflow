"""Unit tests for the idempotent local-to-S3 resume migration utility."""

import io
from pathlib import Path
from types import SimpleNamespace

from scripts.migrate_resumes_to_s3 import migrate_resumes
from app.services.storage import LocalStorageBackend, S3StorageBackend


class _FakeS3Client:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:
        self.objects[(Bucket, Key)] = Body

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, io.BytesIO]:
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def head_object(self, *, Bucket: str, Key: str) -> dict[str, int]:
        if (Bucket, Key) not in self.objects:
            raise KeyError("NotFound")
        return {"ContentLength": len(self.objects[(Bucket, Key)])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        self.objects.pop((Bucket, Key), None)


class _FakeQuery:
    def __init__(self, rows: list[SimpleNamespace]) -> None:
        self._rows = rows

    def order_by(self, *_args: object) -> "_FakeQuery":
        return self

    def limit(self, n: int) -> "_FakeQuery":
        return _FakeQuery(self._rows[:n])

    def all(self) -> list[SimpleNamespace]:
        return self._rows


class _FakeDB:
    def __init__(self, rows: list[SimpleNamespace]) -> None:
        self._rows = rows

    def query(self, *_args: object) -> _FakeQuery:
        return _FakeQuery(self._rows)


def test_migration_dry_run_apply_idempotent_and_guards(tmp_path: Path) -> None:
    local = LocalStorageBackend(base_dir=str(tmp_path))
    stored_name, storage_path, _ = local.save(b"%PDF-1.4 resume", ".pdf")

    fake_s3 = _FakeS3Client()
    s3 = S3StorageBackend(bucket="mig-bucket", prefix="resumes", client=fake_s3)

    rows = [
        SimpleNamespace(id="r-ok", stored_filename=stored_name, storage_path=storage_path),
        SimpleNamespace(id="r-missing", stored_filename="missing.pdf", storage_path=str(tmp_path / "missing.pdf")),
        SimpleNamespace(id="r-escape", stored_filename="escape.pdf", storage_path=str(tmp_path.parent / "secret.pdf")),
    ]
    db = _FakeDB(rows)

    # Dry-run uploads nothing
    dry = migrate_resumes(db_session=db, local_storage=local, target_storage=s3, dry_run=True, prefix="resumes")
    assert dry["scanned"] == 3
    assert dry["migrated"] == 1
    assert dry["missing_local"] == 1
    assert dry["failed"] == 1
    assert fake_s3.objects == {}

    # Apply uploads and preserves local file
    applied = migrate_resumes(db_session=db, local_storage=local, target_storage=s3, dry_run=False, prefix="resumes")
    assert applied["migrated"] == 1
    assert local.exists(storage_path) is True
    assert s3.read(f"resumes/{stored_name}") == b"%PDF-1.4 resume"

    # Re-running is idempotent (skips existing destination object)
    rerun = migrate_resumes(db_session=db, local_storage=local, target_storage=s3, dry_run=False, prefix="resumes")
    assert rerun["migrated"] == 0
    assert rerun["skipped_existing"] == 1
