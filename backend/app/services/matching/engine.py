"""Main explainable AI candidate-job matching engine."""

from dataclasses import dataclass, field

from app.core.config import settings
from app.services.matching.explainer import build_match_explanation
from app.services.matching.job_requirements import extract_job_requirements
from app.services.matching.scoring import (
    score_experience_relevance,
    score_semantic_fit,
    score_skill_coverage,
)
from app.services.matching.skill_normalizer import normalize_skills


@dataclass
class MatchEvaluation:
    overall_score: float
    semantic_score: float
    required_skill_score: float
    preferred_skill_score: float
    experience_score: float
    matched_required_skills: list[str] = field(default_factory=list)
    matched_preferred_skills: list[str] = field(default_factory=list)
    missing_required_skills: list[str] = field(default_factory=list)
    relevant_projects: list[str] = field(default_factory=list)
    explanation: str = ""
    limitations: list[str] = field(default_factory=list)
    scoring_version: str = "1.0.0"


def evaluate_match(
    *,
    resume_text: str,
    candidate_skills: list[str],
    candidate_years_experience: float,
    job_title: str,
    job_description: str,
    job_requirements_text: str = "",
    required_skills: list[str] | None = None,
    preferred_skills: list[str] | None = None,
    min_years_experience: float = 0.0,
    candidate_projects: list[str] | None = None,
) -> MatchEvaluation:
    weights = settings.matching_weights
    req = extract_job_requirements(
        title=job_title,
        description=job_description,
        requirements_text=job_requirements_text,
        explicit_required=required_skills,
        explicit_preferred=preferred_skills,
        min_years_experience=min_years_experience,
    )

    cand_skills_norm = normalize_skills(candidate_skills)
    sem_score, backend_used = score_semantic_fit(resume_text, req.combined_text)
    req_score, matched_req, missing_req = score_skill_coverage(cand_skills_norm, req.required_skills)
    pref_score, matched_pref, _ = score_skill_coverage(cand_skills_norm, req.preferred_skills)
    exp_score = score_experience_relevance(candidate_years_experience, req.min_years_experience)

    overall = round(
        sem_score * weights["semantic"]
        + req_score * weights["required_skills"]
        + pref_score * weights["preferred_skills"]
        + exp_score * weights["experience"],
        2,
    )

    explanation, limitations = build_match_explanation(
        overall_score=overall,
        semantic_score=sem_score,
        required_skill_score=req_score,
        preferred_skill_score=pref_score,
        experience_score=exp_score,
        matched_required=matched_req,
        missing_required=missing_req,
        matched_preferred=matched_pref,
        candidate_years=candidate_years_experience,
        min_required_years=req.min_years_experience,
        weights=weights,
        embedding_backend=backend_used,
    )

    relevant_projects = [
        p for p in (candidate_projects or [])
        if any(s in p.lower() for s in matched_req + matched_pref)
    ]

    return MatchEvaluation(
        overall_score=overall,
        semantic_score=sem_score,
        required_skill_score=req_score,
        preferred_skill_score=pref_score,
        experience_score=exp_score,
        matched_required_skills=matched_req,
        matched_preferred_skills=matched_pref,
        missing_required_skills=missing_req,
        relevant_projects=relevant_projects,
        explanation=explanation,
        limitations=limitations,
    )
