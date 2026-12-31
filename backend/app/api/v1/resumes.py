"""Resume upload, listing, retrieval, and deletion endpoints."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.errors import AppError, ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import CandidateProfile, Resume, User
from app.schemas.candidate import ResumeResponse
from app.services.file_validation import validate_resume_upload
from app.services.storage import get_storage

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _ensure_profile(user: User, db: Session) -> CandidateProfile:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    if not profile:
        profile = CandidateProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


@router.post("", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Resume:
    max_bytes = settings.max_upload_size_bytes
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise AppError(
            f"File exceeds maximum size limit of {settings.max_upload_size_mb} MB",
            code="file_too_large",
            status_code=413,
        )
    safe_name, ext = validate_resume_upload(file.filename or "resume.pdf", file.content_type, data)
    storage = get_storage()
    stored_name, storage_path, digest = storage.save(data, ext)

    profile = _ensure_profile(current_user, db)
    resume = Resume(
        candidate_profile_id=profile.id,
        original_filename=safe_name,
        stored_filename=stored_name,
        content_type=file.content_type or ("application/pdf" if ext == ".pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        file_size_bytes=len(data),
        storage_path=storage_path,
        sha256_hash=digest,
        parse_status="pending",
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=list[ResumeResponse])
def list_my_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Resume]:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        return []
    return db.query(Resume).filter(Resume.candidate_profile_id == profile.id).order_by(Resume.created_at.desc()).all()


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise NotFoundError("Resume")
    profile = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_profile_id).first()
    if not profile or profile.user_id != current_user.id:
        raise ForbiddenError("You can only delete your own resumes")
    get_storage().delete(resume.storage_path)
    db.delete(resume)
    db.commit()
