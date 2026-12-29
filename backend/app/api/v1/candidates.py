"""Candidate profile and recruiter candidate-directory endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_org_ids
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import Application, CandidateProfile, CandidateSkill, Skill, User
from app.schemas.candidate import CandidateProfileResponse, CandidateProfileUpdate

router = APIRouter(prefix="/candidates", tags=["candidates"])


def _get_or_create_profile(user: User, db: Session) -> CandidateProfile:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    if not profile:
        profile = CandidateProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


@router.get("/me", response_model=CandidateProfileResponse)
def get_my_candidate_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CandidateProfile:
    profile = _get_or_create_profile(current_user, db)
    db.commit()
    db.refresh(profile)
    return profile


@router.patch("/me", response_model=CandidateProfileResponse)
def update_my_candidate_profile(
    payload: CandidateProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CandidateProfile:
    profile = _get_or_create_profile(current_user, db)
    data = payload.model_dump(exclude_unset=True)
    skills = data.pop("skills", None)
    for field, value in data.items():
        setattr(profile, field, value)
    if skills is not None:
        db.query(CandidateSkill).filter(CandidateSkill.candidate_profile_id == profile.id).delete()
        seen: set[str] = set()
        for raw_skill in skills:
            norm = raw_skill.strip().lower()
            if not norm or norm in seen:
                continue
            seen.add(norm)
            skill = db.query(Skill).filter(Skill.normalized_name == norm).first()
            if not skill:
                skill = Skill(name=raw_skill.strip(), normalized_name=norm)
                db.add(skill)
                db.flush()
            db.add(CandidateSkill(candidate_profile_id=profile.id, skill_id=skill.id))
    db.commit()
    db.refresh(profile)
    return profile
