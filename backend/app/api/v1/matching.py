"""AI matching evaluation and candidate ranking endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_org_membership
from app.core.errors import AppError, ForbiddenError, NotFoundError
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


def _candidate_skills_and_context(user: User, db: Session) -> tuple[CandidateProfile | None, list[str], str, float, list[str]]:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    if not profile:
        return None, [], "", 0.0, []
    cand_skills = [
        s.normalized_name
        for _, s in (
            db.query(CandidateSkill, Skill)
            .join(Skill, Skill.id == CandidateSkill.skill_id)
            .filter(CandidateSkill.candidate_profile_id == profile.id)
            .all()
        )
    ]
    # Deliberately omit name, email, phone, and location for fairness.
    context_text = f"{profile.headline or ''} {profile.summary or ''}".strip()
    years = profile.years_experience or 0.0
    projects = [p.get("name", "") for p in (profile.projects or []) if isinstance(p, dict)]
    return profile, cand_skills, context_text, years, projects


@router.get("/candidates/me/recommendations")
def get_job_recommendations(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Return explainable job recommendations excluding already-applied and draft jobs."""
    profile, cand_skills, context_text, years, projects = _candidate_skills_and_context(current_user, db)
    applied_job_ids: set[str] = set()
    if profile:
        applied_job_ids = {
            row[0]
            for row in db.query(Application.job_id)
            .filter(Application.candidate_profile_id == profile.id)
            .all()
        }

    jobs_q = db.query(Job).filter(Job.status == "published")
    if applied_job_ids:
        jobs_q = jobs_q.filter(~Job.id.in_(applied_job_ids))
    published_jobs = jobs_q.all()
    if not published_jobs:
        return []

    job_ids = [j.id for j in published_jobs]
    skill_map: dict[str, tuple[list[str], list[str]]] = {jid: ([], []) for jid in job_ids}
    skill_rows = (
        db.query(JobSkill, Skill)
        .join(Skill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id.in_(job_ids))
        .all()
    )
    for js, sk in skill_rows:
        target = skill_map[js.job_id][0] if js.is_required else skill_map[js.job_id][1]
        target.append(sk.normalized_name)

    recommendations: list[dict[str, Any]] = []
    for job in published_jobs:
        req_skills, pref_skills = skill_map[job.id]
        ev = evaluate_match(
            resume_text=context_text,
            candidate_skills=cand_skills,
            candidate_years_experience=years,
            job_title=job.title,
            job_description=job.description,
            job_requirements_text=job.requirements,
            required_skills=req_skills,
            preferred_skills=pref_skills,
            min_years_experience=job.min_years_experience,
            candidate_projects=projects,
        )
        recommendations.append(
            {
                "job_id": job.id,
                "title": job.title,
                "category": job.category,
                "location": job.location,
                "is_remote": job.is_remote,
                "overall_score": ev.overall_score,
                "skill_match_percent": round(ev.required_skill_score * 100, 1),
                "experience_score": ev.experience_score,
                "matched_required_skills": ev.matched_required_skills,
                "matched_preferred_skills": ev.matched_preferred_skills,
                "missing_required_skills": ev.missing_required_skills,
                "explanation": ev.explanation,
                "limitations": ev.limitations,
            }
        )
    recommendations.sort(key=lambda r: r["overall_score"], reverse=True)
    return recommendations[:limit]


@router.get("/jobs/{job_id}/skill-gap")
def get_skill_gap_analysis(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compare authenticated candidate skills against a published job's requirements."""
    job = db.query(Job).filter(Job.id == job_id, Job.status == "published").first()
    if not job:
        raise NotFoundError("Published job")

    _, cand_skills, _, _, _ = _candidate_skills_and_context(current_user, db)
    cand_set = {s.strip().lower() for s in cand_skills if s and s.strip()}

    rows = (
        db.query(JobSkill, Skill)
        .join(Skill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id == job.id)
        .all()
    )
    required = sorted({s.normalized_name for js, s in rows if js.is_required})
    preferred = sorted({s.normalized_name for js, s in rows if not js.is_required})

    matched_req = [s for s in required if s in cand_set]
    missing_req = [s for s in required if s not in cand_set]
    matched_pref = [s for s in preferred if s in cand_set]
    missing_pref = [s for s in preferred if s not in cand_set]

    total_skills = len(required) + len(preferred)
    matched_total = len(matched_req) + len(matched_pref)
    coverage = round((matched_total / total_skills) * 100, 1) if total_skills > 0 else 100.0

    return {
        "job_id": job.id,
        "job_title": job.title,
        "skill_coverage_percent": coverage,
        "matched_required_skills": matched_req,
        "missing_required_skills": missing_req,
        "matched_preferred_skills": matched_pref,
        "missing_preferred_skills": missing_pref,
        "suggested_learning_areas": missing_req + missing_pref,
        "limitations": [
            "Skill gap analysis compares explicitly listed profile skills only; unrecorded skills are treated as missing.",
            "Recommendations are informational aids and do not determine hiring eligibility.",
        ],
    }


class CandidateCompareRequest(BaseModel):
    application_ids: list[str] = Field(..., min_length=2, max_length=5)


def _load_job_applicants_enriched(job: Job, db: Session) -> list[dict[str, Any]]:
    """Batch-load job applicants with match scores, skills, and education (no N+1)."""
    apps = db.query(Application).filter(Application.job_id == job.id).all()
    if not apps:
        return []

    app_ids = [a.id for a in apps]
    profile_ids = list({a.candidate_profile_id for a in apps})
    resume_ids = [a.resume_id for a in apps if a.resume_id]

    profiles = {
        p.id: p
        for p in db.query(CandidateProfile).filter(CandidateProfile.id.in_(profile_ids)).all()
    }
    match_map = {
        m.application_id: m
        for m in db.query(MatchResult).filter(MatchResult.application_id.in_(app_ids)).all()
    }
    skills_by_profile: dict[str, set[str]] = {pid: set() for pid in profile_ids}
    for cs, sk in (
        db.query(CandidateSkill, Skill)
        .join(Skill, Skill.id == CandidateSkill.skill_id)
        .filter(CandidateSkill.candidate_profile_id.in_(profile_ids))
        .all()
    ):
        skills_by_profile[cs.candidate_profile_id].add(sk.normalized_name)

    parsed_by_resume: dict[str, ParsedResume] = {}
    if resume_ids:
        parsed_by_resume = {
            pr.resume_id: pr
            for pr in db.query(ParsedResume).filter(ParsedResume.resume_id.in_(resume_ids)).all()
        }

    job_skill_rows = (
        db.query(JobSkill, Skill)
        .join(Skill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id == job.id)
        .all()
    )
    pref_skills = {s.normalized_name for js, s in job_skill_rows if not js.is_required}

    entries: list[dict[str, Any]] = []
    for app_record in apps:
        res = match_map.get(app_record.id)
        if not res:
            res = _compute_and_store_match(app_record, db)
        profile = profiles.get(app_record.candidate_profile_id)
        parsed = parsed_by_resume.get(app_record.resume_id) if app_record.resume_id else None
        cand_skills = set(skills_by_profile.get(app_record.candidate_profile_id, set()))
        if parsed and parsed.extracted_skills:
            cand_skills.update(s.strip().lower() for s in parsed.extracted_skills if isinstance(s, str))
        years = max(
            profile.years_experience if profile else 0.0,
            parsed.total_years_experience if parsed and parsed.total_years_experience else 0.0,
        )
        matched_pref = res.matched_preferred_skills or []
        missing_pref = sorted(s for s in pref_skills if s not in set(matched_pref))
        education = (profile.education if profile and profile.education else None) or (
            parsed.extracted_education if parsed and parsed.extracted_education else []
        )
        entries.append(
            {
                "application_id": app_record.id,
                "candidate_profile_id": app_record.candidate_profile_id,
                "resume_id": app_record.resume_id,
                "status": app_record.status,
                "headline": profile.headline if profile else None,
                "years_experience": round(years, 1),
                "skills": sorted(cand_skills),
                "education": education,
                "overall_score": res.overall_score,
                "semantic_score": res.semantic_score,
                "required_skill_score": res.required_skill_score,
                "preferred_skill_score": res.preferred_skill_score,
                "experience_score": res.experience_score,
                "matched_required_skills": res.matched_required_skills or [],
                "matched_preferred_skills": matched_pref,
                "missing_required_skills": res.missing_required_skills or [],
                "missing_preferred_skills": missing_pref,
                "relevant_projects": res.relevant_projects or [],
                "explanation": res.explanation,
                "limitations": res.limitations or [],
            }
        )
    return entries


@router.get("/jobs/{job_id}/discover-candidates")
def discover_candidates_for_job(
    job_id: str,
    q: str | None = Query(default=None, max_length=120),
    skill: str | None = Query(default=None, max_length=80),
    min_years: float = Query(default=0.0, ge=0.0, le=60.0),
    sort_by: str = Query(default="score", pattern="^(score|experience|required_skills)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Recruiter-facing, org-isolated candidate discovery with filters, sorting, and pagination."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    if current_user.role == "candidate":
        raise ForbiddenError("Recruiter or hiring manager access required")
    verify_org_membership(job.organization_id, current_user, db)

    entries = _load_job_applicants_enriched(job, db)
    if q and q.strip():
        needle = q.strip().lower()
        entries = [
            e
            for e in entries
            if needle in (e["headline"] or "").lower()
            or any(needle in s for s in e["skills"])
            or needle in (e["explanation"] or "").lower()
        ]
    if skill and skill.strip():
        req_skill = skill.strip().lower()
        entries = [e for e in entries if any(req_skill in s for s in e["skills"])]
    if min_years > 0:
        entries = [e for e in entries if e["years_experience"] >= min_years]

    sort_keys = {
        "score": lambda e: e["overall_score"],
        "experience": lambda e: e["years_experience"],
        "required_skills": lambda e: e["required_skill_score"],
    }
    entries.sort(key=sort_keys[sort_by], reverse=True)

    total = len(entries)
    start = (page - 1) * page_size
    return {
        "job_id": job.id,
        "job_title": job.title,
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": entries[start : start + page_size],
        "fairness_notice": "Ranking uses job-relevant skills, experience, and project alignment only. Protected attributes are excluded and decisions remain with human recruiters.",
    }


@router.post("/jobs/{job_id}/compare-candidates")
def compare_candidates_for_job(
    job_id: str,
    payload: CandidateCompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compare 2 to 5 applicants side-by-side for the same job within the caller's organization."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise NotFoundError("Job")
    if current_user.role == "candidate":
        raise ForbiddenError("Recruiter or hiring manager access required")
    verify_org_membership(job.organization_id, current_user, db)

    requested_ids = list(dict.fromkeys(payload.application_ids))
    if len(requested_ids) < 2:
        raise AppError("Select at least 2 distinct applications to compare", code="invalid_comparison", status_code=400)

    enriched = {e["application_id"]: e for e in _load_job_applicants_enriched(job, db)}
    missing = [aid for aid in requested_ids if aid not in enriched]
    if missing:
        raise NotFoundError("One or more applications for this job")

    candidates = [enriched[aid] for aid in requested_ids]
    candidates.sort(key=lambda e: e["overall_score"], reverse=True)
    return {
        "job_id": job.id,
        "job_title": job.title,
        "candidates": candidates,
        "fairness_notice": "Comparison excludes names, photos, and protected attributes. Final hiring decisions require human review.",
    }
