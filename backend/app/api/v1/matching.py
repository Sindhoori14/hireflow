"""AI matching evaluation and candidate ranking endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import ForbiddenError, NotFoundError
from app.db.session import get_db
from app.models import (
    Application,
    CandidateProfile,
    CandidateSkill,
    Job,
    JobSkill,
    MatchResult,
    ParsedResume,
    Skill,
    User,
)
from app.services.matching.engine import evaluate_match

router = APIRouter(tags=["matching"])


def _compute_and_store_match(app_record: Application, db: Session) -> MatchResult:
    job = db.query(Job).filter(Job.id == app_record.job_id).first()
    profile = db.query(CandidateProfile).filter(CandidateProfile.id == app_record.candidate_profile_id).first()
    if not job or not profile:
        raise NotFoundError("Job or candidate profile")

    job_skill_rows = (
        db.query(JobSkill, Skill)
        .join(Skill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id == job.id)
        .all()
    )
    req_skills = [s.normalized_name for js, s in job_skill_rows if js.is_required]
    pref_skills = [s.normalized_name for js, s in job_skill_rows if not js.is_required]

    cand_skills = [
        s.normalized_name
        for _, s in (
            db.query(CandidateSkill, Skill)
            .join(Skill, Skill.id == CandidateSkill.skill_id)
            .filter(CandidateSkill.candidate_profile_id == profile.id)
            .all()
        )
    ]
    resume_text = f"{profile.headline or ''} {profile.summary or ''}".strip()
    years = profile.years_experience
    if app_record.resume_id:
        parsed = db.query(ParsedResume).filter(ParsedResume.resume_id == app_record.resume_id).first()
        if parsed:
            resume_text = parsed.raw_text or resume_text
            cand_skills = list(set(cand_skills + (parsed.extracted_skills or [])))
            years = max(years, parsed.total_years_experience or 0.0)

    ev = evaluate_match(
        resume_text=resume_text,
        candidate_skills=cand_skills,
        candidate_years_experience=years,
        job_title=job.title,
        job_description=job.description,
        job_requirements_text=job.requirements,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        min_years_experience=job.min_years_experience,
        candidate_projects=[p.get("name", "") for p in (profile.projects or []) if isinstance(p, dict)],
    )

    result = db.query(MatchResult).filter(MatchResult.application_id == app_record.id).first()
    if not result:
        result = MatchResult(application_id=app_record.id)
        db.add(result)

    result.overall_score = ev.overall_score
    result.semantic_score = ev.semantic_score
    result.required_skill_score = ev.required_skill_score
    result.preferred_skill_score = ev.preferred_skill_score
    result.experience_score = ev.experience_score
    result.matched_required_skills = ev.matched_required_skills
    result.matched_preferred_skills = ev.matched_preferred_skills
    result.missing_required_skills = ev.missing_required_skills
    result.relevant_projects = ev.relevant_projects
    result.explanation = ev.explanation
    result.limitations = ev.limitations
    result.scoring_version = ev.scoring_version
    db.commit()
    db.refresh(result)
    return result


@router.post("/applications/{application_id}/match")
def run_match_for_application(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    app_record = db.query(Application).filter(Application.id == application_id).first()
    if not app_record:
        raise NotFoundError("Application")
    if current_user.role == "candidate":
        raise ForbiddenError("Recruiter or hiring manager access required")
    verify_org_membership(app_record.organization_id, current_user, db)
    res = _compute_and_store_match(app_record, db)
    return {
        "application_id": app_record.id,
        "overall_score": res.overall_score,
        "semantic_score": res.semantic_score,
        "required_skill_score": res.required_skill_score,
        "preferred_skill_score": res.preferred_skill_score,
        "experience_score": res.experience_score,
        "matched_required_skills": res.matched_required_skills,
        "matched_preferred_skills": res.matched_preferred_skills,
        "missing_required_skills": res.missing_required_skills,
        "relevant_projects": res.relevant_projects,
        "explanation": res.explanation,
        "limitations": res.limitations,
    }


@router.get("/jobs/{job_id}/ranked-candidates")
def rank_candidates_for_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    if current_user.role == "candidate":
        raise ForbiddenError("Recruiter or hiring manager access required")
    verify_org_membership(job.organization_id, current_user, db)

    apps = db.query(Application).filter(Application.job_id == job.id).all()
    ranked: list[dict[str, Any]] = []
    for app_record in apps:
        res = db.query(MatchResult).filter(MatchResult.application_id == app_record.id).first()
        if not res:
            res = _compute_and_store_match(app_record, db)
        ranked.append(
            {
                "application_id": app_record.id,
                "candidate_profile_id": app_record.candidate_profile_id,
                "status": app_record.status,
                "overall_score": res.overall_score,
                "required_skill_score": res.required_skill_score,
                "missing_required_skills": res.missing_required_skills,
                "explanation": res.explanation,
            }
        )
    ranked.sort(key=lambda x: x["overall_score"], reverse=True)
    return ranked
