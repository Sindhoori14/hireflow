"""Endpoints to trigger resume parsing, inspect results, and allow manual correction."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_org_ids
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, CandidateProfile, ParsedResume, Resume, User
from app.services.parsing.pipeline import parse_resume_bytes
from app.services.storage import get_storage

router = APIRouter(prefix="/resumes/{resume_id}", tags=["resume-parsing"])


class ParsedResumeCorrection(BaseModel):
    extracted_name: str | None = None
    extracted_email: str | None = None
    extracted_phone: str | None = None
    extracted_skills: list[str] | None = None
    extracted_education: list[dict[str, Any]] | None = None
    extracted_experience: list[dict[str, Any]] | None = None
    total_years_experience: float | None = Field(default=None, ge=0.0, le=60.0)


def _authorize_resume(resume_id: str, user: User, db: Session) -> Resume:
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise NotFoundError("Resume")
    if user.role == "candidate":
        profile = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_profile_id).first()
        if not profile or profile.user_id != user.id:
            raise ForbiddenError("Not authorized to access this resume")
        return resume
    org_ids = get_user_org_ids(user, db)
    if not org_ids:
        raise ForbiddenError("Not authorized to access this resume")
    linked = (
        db.query(Application.id)
        .filter(
            Application.candidate_profile_id == resume.candidate_profile_id,
            Application.organization_id.in_(org_ids),
        )
        .first()
    )
    if not linked:
        raise ForbiddenError("Not authorized to access this resume")
    return resume


@router.post("/parse")
def parse_resume_endpoint(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    resume = _authorize_resume(resume_id, current_user, db)
    ext = "." + resume.original_filename.rsplit(".", 1)[-1].lower() if "." in resume.original_filename else ".pdf"
    try:
        raw_bytes = get_storage().read(resume.storage_path)
        parsed = parse_resume_bytes(raw_bytes, ext)
        resume.parse_status = "completed"
        resume.parse_error = None
    except Exception as exc:
        resume.parse_status = "failed"
        resume.parse_error = str(exc)
        db.commit()
        raise

    record = db.query(ParsedResume).filter(ParsedResume.resume_id == resume.id).first()
    if not record:
        record = ParsedResume(resume_id=resume.id)
        db.add(record)

    record.raw_text = parsed.raw_text
    record.extracted_name = parsed.name
    record.extracted_email = parsed.email
    record.extracted_phone = parsed.phone
    record.extracted_skills = parsed.skills
    record.extracted_education = parsed.education
    record.extracted_experience = parsed.experience
    record.total_years_experience = parsed.total_years_experience
    record.confidence_score = parsed.confidence_score
    record.user_corrected = False
    db.commit()
    db.refresh(record)
    return {
        "resume_id": resume.id,
        "parse_status": resume.parse_status,
        "extracted_name": record.extracted_name,
        "extracted_email": record.extracted_email,
        "extracted_phone": record.extracted_phone,
        "extracted_skills": record.extracted_skills,
        "extracted_education": record.extracted_education,
        "extracted_experience": record.extracted_experience,
        "total_years_experience": record.total_years_experience,
        "confidence_score": record.confidence_score,
        "user_corrected": record.user_corrected,
    }


@router.get("/parsed")
def get_parsed_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return stored extraction results and status without re-parsing the file."""
    resume = _authorize_resume(resume_id, current_user, db)
    record = db.query(ParsedResume).filter(ParsedResume.resume_id == resume.id).first()
    if not record:
        return {
            "resume_id": resume.id,
            "parse_status": resume.parse_status,
            "parse_error": resume.parse_error,
            "extracted_skills": [],
            "extracted_education": [],
            "extracted_experience": [],
            "total_years_experience": 0.0,
            "confidence_score": 0.0,
            "user_corrected": False,
        }
    return {
        "resume_id": resume.id,
        "parse_status": resume.parse_status,
        "parse_error": resume.parse_error,
        "extracted_name": record.extracted_name,
        "extracted_email": record.extracted_email,
        "extracted_phone": record.extracted_phone,
        "extracted_skills": record.extracted_skills or [],
        "extracted_education": record.extracted_education or [],
        "extracted_experience": record.extracted_experience or [],
        "total_years_experience": record.total_years_experience,
        "confidence_score": record.confidence_score,
        "user_corrected": record.user_corrected,
    }


@router.patch("/parsed")
def correct_parsed_resume(
    resume_id: str,
    payload: ParsedResumeCorrection,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    resume = _authorize_resume(resume_id, current_user, db)
    record = db.query(ParsedResume).filter(ParsedResume.resume_id == resume.id).first()
    if not record:
        record = ParsedResume(resume_id=resume.id)
        db.add(record)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    record.user_corrected = True
    db.commit()
    db.refresh(record)
    return {"resume_id": resume.id, "user_corrected": True, "extracted_skills": record.extracted_skills}
