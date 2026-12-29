"""Reusable candidate filtering helpers."""

from sqlalchemy import or_
from sqlalchemy.orm import Query

from app.models import CandidateProfile, CandidateSkill, Skill


def filter_candidates(
    query: Query,
    *,
    keyword: str | None = None,
    location: str | None = None,
    min_years: float | None = None,
    max_years: float | None = None,
    skills: list[str] | None = None,
) -> Query:
    if keyword:
        term = f"%{keyword.strip()}%"
        query = query.filter(or_(CandidateProfile.headline.ilike(term), CandidateProfile.summary.ilike(term)))
    if location:
        query = query.filter(CandidateProfile.location.ilike(f"%{location.strip()}%"))
    if min_years is not None:
        query = query.filter(CandidateProfile.years_experience >= min_years)
    if max_years is not None:
        query = query.filter(CandidateProfile.years_experience <= max_years)
    if skills:
        norms = [s.strip().lower() for s in skills if s.strip()]
        if norms:
            query = (
                query.join(CandidateSkill, CandidateSkill.candidate_profile_id == CandidateProfile.id)
                .join(Skill, Skill.id == CandidateSkill.skill_id)
                .filter(Skill.normalized_name.in_(norms))
            )
    return query
