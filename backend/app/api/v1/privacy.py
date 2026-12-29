"""Candidate data privacy, consent, export, and deletion-request endpoints."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Application, CandidateProfile, RefreshToken, Resume, User
from app.services.storage import get_storage

router = APIRouter(prefix="/privacy", tags=["privacy"])


@router.get("/my-data")
def export_my_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    resumes = (
        db.query(Resume).filter(Resume.candidate_profile_id == profile.id).all()
        if profile else []
    )
    apps = (
        db.query(Application).filter(Application.candidate_profile_id == profile.id).all()
        if profile else []
    )
    return {
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "role": current_user.role,
            "data_consent_at": current_user.data_consent_at.isoformat() if current_user.data_consent_at else None,
        },
        "profile": {
            "headline": profile.headline,
            "location": profile.location,
            "years_experience": profile.years_experience,
        } if profile else None,
        "resumes": [{"id": r.id, "filename": r.original_filename, "uploaded_at": r.created_at.isoformat()} for r in resumes],
        "applications": [{"id": a.id, "job_id": a.job_id, "status": a.status} for a in apps],
    }


@router.delete("/my-account")
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if profile:
        storage = get_storage()
        for resume in db.query(Resume).filter(Resume.candidate_profile_id == profile.id).all():
            storage.delete(resume.storage_path)
            db.delete(resume)

    current_user.deletion_requested_at = now
    current_user.is_active = False
    current_user.email = f"deleted-{current_user.id}@anonymized.local"
    current_user.full_name = "Deleted User"
    db.query(RefreshToken).filter(
        RefreshToken.user_id == current_user.id,
        RefreshToken.revoked_at.is_(None),
    ).update({"revoked_at": now})
    db.commit()
    return {"status": "deleted", "message": "Account anonymized, resumes purged, and active sessions revoked."}
