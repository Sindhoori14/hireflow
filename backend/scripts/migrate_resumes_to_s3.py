"""Idempotent CLI to migrate resume files from local storage to S3-compatible object storage.

Never deletes local files or database records, and never overwrites existing destination objects.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Allow running directly as `python backend/scripts/migrate_resumes_to_s3.py`.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.models import Resume
from app.services.storage import LocalStorageBackend, S3StorageBackend, StorageBackend


def migrate_resumes(
    *,
    db_session: Any,
    local_storage: LocalStorageBackend,
    target_storage: StorageBackend,
    dry_run: bool = True,
    limit: int | None = None,
    prefix: str = "resumes",
) -> dict[str, Any]:
    """Migrate Resume rows referencing local files into target object storage."""
    clean_prefix = prefix.strip().strip("/")
    query = db_session.query(Resume).order_by(Resume.created_at.asc())
    if limit is not None and limit > 0:
        query = query.limit(limit)
    rows = query.all()

    summary: dict[str, Any] = {
        "dry_run": dry_run,
        "scanned": len(rows),
        "migrated": 0,
        "skipped_existing": 0,
        "missing_local": 0,
        "failed": 0,
        "errors": [],
    }

    for resume in rows:
        dest_key = f"{clean_prefix}/{resume.stored_filename}" if clean_prefix else resume.stored_filename
        try:
            if not local_storage.exists(resume.storage_path):
                summary["missing_local"] += 1
                summary["errors"].append({"resume_id": resume.id, "reason": "local_file_missing"})
                continue
        except ValueError:
            summary["failed"] += 1
            summary["errors"].append({"resume_id": resume.id, "reason": "unsafe_local_path"})
            continue

        if target_storage.exists(dest_key):
            summary["skipped_existing"] += 1
            continue

        if dry_run:
            summary["migrated"] += 1
            continue

        try:
            data = local_storage.read(resume.storage_path)
            if isinstance(target_storage, S3StorageBackend):
                target_storage._client.put_object(  # noqa: SLF001
                    Bucket=target_storage.bucket,
                    Key=dest_key,
                    Body=data,
                )
            else:
                target_storage.save(data, Path(resume.stored_filename).suffix or ".pdf")
            if not target_storage.exists(dest_key):
                raise RuntimeError("post_upload_verification_failed")
            summary["migrated"] += 1
        except Exception as exc:
            summary["failed"] += 1
            summary["errors"].append({"resume_id": resume.id, "reason": type(exc).__name__})

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate HireFlow resumes from local disk to S3 storage.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Report what would be migrated without uploading.")
    mode.add_argument("--apply", action="store_true", help="Perform idempotent uploads to S3-compatible storage.")
    parser.add_argument("--limit", type=int, default=None, help="Optional maximum number of resume rows to inspect.")
    args = parser.parse_args()

    local_storage = LocalStorageBackend()
    target_storage = S3StorageBackend()
    db = SessionLocal()
    try:
        report = migrate_resumes(
            db_session=db,
            local_storage=local_storage,
            target_storage=target_storage,
            dry_run=bool(args.dry_run),
            limit=args.limit,
            prefix=target_storage.prefix,
        )
    finally:
        db.close()

    print(json.dumps(report, indent=2))
    return 1 if report["failed"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
